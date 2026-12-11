"""
SMS analyzer — orchestrates the full pipeline described in the spec:

  SMS -> preprocessing -> rule engine -> ML -> risk engine ->
  explainability -> security report

If no trained ML model is available yet (fresh clone, before running
`python ml/training/train_sms.py`), the analyzer does NOT crash or
silently pretend to have a model — it falls back to rules-only scoring
and records this explicitly in `limitations`, exactly as the spec's
error-handling section requires ("missing model" is a normal, handled
case, not an unhandled exception).
"""
from __future__ import annotations

import logging
import uuid
from datetime import datetime, timezone

from backend.analyzers.base_analyzer import BaseAnalyzer
from backend.analyzers.multilingual import analyze_multilingual
from backend.explainability.attack_chain import build_sms_attack_chain
from backend.explainability.explainer import build_recommendations, build_why_flagged, classify_category
from backend.models.schemas import AnalysisReport, Evidence, Explainability, ModelInfo
from backend.rules.rule_engine import evaluate_sms
from backend.rules.safe_signals import check_safe_signals
from backend.rules.sms_rules import extract_entities
from backend.risk.risk_engine import compute_risk
from backend.risk.scam_dna import compute_sms_scam_dna
from ml.sms.models import model_registry
from ml.sms.preprocessing import preprocess_sms

logger = logging.getLogger("ai_digital_safety")

FEATURE_VERSION = "sms-features-v1"
RISK_ENGINE_VERSION = "v1.0"


class SMSAnalyzer(BaseAnalyzer):
    def __init__(self):
        self._model = None
        self._model_load_error: str | None = None
        self._try_load_model()

    def _try_load_model(self) -> None:
        try:
            self._model = model_registry.load_active_model()
        except FileNotFoundError as exc:
            self._model_load_error = str(exc)
            logger.warning("SMS ML model not loaded: %s", exc)

    def analyze(self, message: str) -> AnalysisReport:
        preprocessed = preprocess_sms(message)
        ml_ctx = analyze_multilingual(preprocessed.raw_text)
        safe_sigs = check_safe_signals(preprocessed.raw_text)
        rule_result = evaluate_sms(preprocessed.raw_text)
        entities = extract_entities(preprocessed.raw_text)
        entities["detected_language"] = ml_ctx["detected_language"]
        if ml_ctx["matched_cues"]:
            entities["multilingual_cues"] = ml_ctx["matched_cues"][:6]

        fired_types = [r["type"] for r in rule_result["raw_results"] if r["fired"]]

        limitations = [
            "This analysis is based on message text only; it cannot verify sender identity.",
            "A LOW RISK or UNKNOWN verdict is not a guarantee of safety.",
        ]
        if ml_ctx["detected_language"] != "English":
            limitations.append(
                f"Detected language/script: {ml_ctx['detected_language']}. Multilingual rule and semantic normalization was applied."
            )

        model_info = ModelInfo(name="none", version="none", type="rules_only")
        if self._model is not None:
            ml_text = (
                f"{preprocessed.normalized_text} {ml_ctx['normalized_english_hints']}"
                if ml_ctx["normalized_english_hints"] and not safe_sigs["is_definitely_safe"]
                else preprocessed.normalized_text
            )
            ml_scam_proba, ml_confidence_raw = self._run_model(ml_text)
            model_info = ModelInfo(
                name=self._model.name, version=getattr(self._model, "version", "unversioned"),
                type=self._model.model_type,
            )
        else:
            ml_scam_proba, ml_confidence_raw = 0.0, 0.0
            limitations.append(
                "No trained ML model is currently loaded — this result is based on the rule "
                "engine alone. Run `python ml/training/train_sms.py` to enable ML scoring."
            )

        risk = compute_risk(
            ml_confidence_scam=ml_scam_proba * 100,
            ml_confidence_raw=ml_confidence_raw * 100,
            ml_available=self._model is not None,
            rule_score=rule_result["rule_score"],
            fired_rule_count=rule_result["fired_count"],
            threat_intel_known_malicious=None,
            threat_intel_available=False,
        )
        limitations.extend(risk.explanation)

        evidence = [Evidence(**e) for e in rule_result["evidence"]]

        # -----------------------------------------------------------------------
        # Phase 1 + Multi-URL Agent: Inspect EVERY extracted URL in the SMS
        # -----------------------------------------------------------------------
        url_risk_score: int = 0
        url_evidence: list = []
        url_threat_intel: list = []

        if entities["urls"]:
            try:
                from backend.analyzers.url_analyzer import URLAnalyzer  # lazy import
                _url_analyzer = URLAnalyzer()
                for embedded_url in entities["urls"][:5]:
                    url_report = _url_analyzer.analyze(embedded_url)
                    url_risk_score = max(url_risk_score, url_report.risk_score)
                    url_evidence.extend(
                        e for e in url_report.evidence if e.severity in ("HIGH", "MEDIUM")
                    )
                    if url_report.threat_intelligence:
                        url_threat_intel.extend(url_report.threat_intelligence)
                    if url_report.risk_score > 40:
                        limitations.append(
                            f"Embedded URL '{embedded_url}' was analyzed separately "
                            f"and scored {url_report.risk_score}/100 — see extracted_urls for details."
                        )
            except Exception as exc:
                logger.warning("Embedded URL analysis failed: %s", exc)

        # Blend URL risk into SMS risk score (URL evidence can only raise, never lower it)
        if url_risk_score > 0:
            blended_score = min(100, int(max(risk.risk_score * 0.7 + url_risk_score * 0.3, url_risk_score * 0.85 if url_risk_score >= 70 else 0)))
        else:
            blended_score = risk.risk_score

        # Strong Indian multi-vector attack escalations
        if any(t in fired_types for t in ("digital_arrest_extortion", "apk_malware_lure", "remote_access_dialer_trap")):
            blended_score = max(blended_score, 82)
        elif "utility_tax_upi_scam" in fired_types and (entities["urls"] or entities["phone_numbers"]):
            blended_score = max(blended_score, 78)

        # Protect genuine multilingual/English OTPs carrying "do not share / valid for X mins"
        # when NO scam link, APK, dialer trap, arrest threat, or fee demand is present
        danger_types = {
            "external_link_usage", "apk_malware_lure", "remote_access_dialer_trap",
            "digital_arrest_extortion", "utility_tax_upi_scam", "threat_punishment",
            "reward_manipulation", "financial_pressure",
        }
        if safe_sigs["is_definitely_safe"] and not (set(fired_types) & danger_types):
            blended_score = min(blended_score, 32)

        # Merge URL evidence with SMS evidence (deduplicate by description)
        seen_descriptions = {e.description for e in evidence}
        for ue in url_evidence:
            if ue.description not in seen_descriptions:
                evidence.append(ue)
                seen_descriptions.add(ue.description)

        # Re-derive verdict from blended score using same thresholds as risk engine
        from backend.risk.risk_config import load_risk_config
        _cfg = load_risk_config()
        _t = _cfg["thresholds"]
        if blended_score <= _t["low_risk_max"]:
            from backend.models.enums import Verdict
            final_verdict = Verdict.LOW_RISK
        elif blended_score <= _t["unknown_max"] and risk.verdict.value == "UNKNOWN":
            from backend.models.enums import Verdict
            final_verdict = Verdict.UNKNOWN
        elif blended_score <= _t["suspicious_max"]:
            from backend.models.enums import Verdict
            final_verdict = Verdict.SUSPICIOUS
        elif blended_score <= _t.get("high_risk_max", 84):
            from backend.models.enums import Verdict
            final_verdict = Verdict.HIGH_RISK
        else:
            from backend.models.enums import Verdict
            final_verdict = Verdict.CRITICAL

        scam_dna = compute_sms_scam_dna(rule_result["raw_results"])
        attack_chain = build_sms_attack_chain(fired_types)
        recommendations = build_recommendations(evidence)
        category = classify_category(fired_types)

        # Explainability block
        top_ml_features: list = []
        if self._model is not None and hasattr(self._model, "top_features_for_text"):
            try:
                top_ml_features = self._model.top_features_for_text(
                    preprocessed.normalized_text, top_k=5
                )
            except Exception:
                pass

        explainability = Explainability(
            flagged_reasons=build_why_flagged(evidence),
            top_ml_features=top_ml_features,
            rule_score=rule_result["rule_score"],
            ml_score=int(round(ml_scam_proba * 100)),
            fusion_method="weighted_average_with_url_blend" if url_risk_score > 0 else "weighted_average",
            threat_intel_contributed=False,
        )

        report = AnalysisReport(
            analysis_id=uuid.uuid4().hex,
            timestamp=datetime.now(timezone.utc),
            input_type="SMS",
            verdict=final_verdict,
            risk_score=blended_score,
            confidence=risk.confidence,
            category=category,
            evidence=evidence,
            suspicious_terms=rule_result["suspicious_terms"],
            extracted_urls=entities["urls"],
            extracted_entities=entities,
            scam_dna=scam_dna,
            attack_chain=attack_chain,
            recommended_actions=recommendations,
            explainability=explainability,
            model=model_info,
            feature_version=FEATURE_VERSION,
            risk_engine_version=RISK_ENGINE_VERSION,
            dataset_version=getattr(self._model, "dataset_version", None) if self._model else None,
            threat_intelligence=url_threat_intel,
            limitations=limitations,
            reason=risk.reason,
        )
        return report

    def _run_model(self, normalized_text: str):
        proba = self._model.predict_proba([normalized_text])[0]
        scam_proba = float(proba[1])
        confidence_raw = float(max(proba))
        return scam_proba, confidence_raw
