"""SMS analysis endpoints — context-aware 2-step flow."""
from __future__ import annotations

import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from backend.database import crud
from backend.database.session import get_db
from backend.models.schemas import (
    AnalysisReport,
    Evidence,
    Explainability,
    ModelInfo,
    SMSAnalyzeRequest,
    SMSAnalyzeResponseWithQuestions,
    SMSContextAnalyzeRequest,
)
from backend.security.validators import ValidationError

router = APIRouter()

_cached_sms_model = None
_model_checked = False


def _get_sms_model():
    global _cached_sms_model, _model_checked
    if not _model_checked:
        try:
            from ml.sms.models import model_registry
            _cached_sms_model = model_registry.load_active_model()
        except Exception:
            _cached_sms_model = None
        _model_checked = True
    return _cached_sms_model


@router.post("/analyze/sms", response_model=SMSAnalyzeResponseWithQuestions)
def analyze_sms_initial(
    request: SMSAnalyzeRequest, db: Session = Depends(get_db)
):
    """Step 1: Classify + extract entities + generate context questions."""
    try:
        from backend.analyzers.sms_classifier import classify_message_type
        from backend.analyzers.entity_extractor import extract_entities
        from backend.rules.safe_signals import check_safe_signals
        from backend.services.context_engine import generate_context_questions
        from ml.sms.preprocessing import preprocess_sms
        from backend.rules.rule_engine import evaluate_sms

        preprocessed = preprocess_sms(request.message)
        text = preprocessed.normalized_text

        sms_class = classify_message_type(text)
        entities = extract_entities(text)
        safe_signals = check_safe_signals(text, request.sender or "")

        rule_result = evaluate_sms(preprocessed.raw_text)
        rule_score = rule_result["rule_score"]

        ml_score = 0
        model = _get_sms_model()
        if model is not None:
            try:
                proba = model.predict_proba([text])[0]
                ml_score = int(float(proba[1]) * 100)
            except Exception:
                pass

        questions = generate_context_questions(sms_class, entities, request.message)

        return SMSAnalyzeResponseWithQuestions(
            analysis_id=uuid.uuid4().hex,
            message=request.message,
            sender=request.sender,
            sms_class=sms_class.value,
            extracted_entities=entities,
            safe_signals=safe_signals,
            questions=questions,
            ml_score=ml_score,
            rule_score=rule_score,
        )
    except ValidationError as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/analyze/sms/context", response_model=AnalysisReport)
def analyze_sms_context(
    request: SMSContextAnalyzeRequest, db: Session = Depends(get_db)
):
    """Step 2: Fuse user answers with ML/rule scores to produce final verdict."""
    try:
        from backend.risk.evidence_fusion import calculate_final_risk
        from backend.risk.scam_dna import compute_sms_scam_dna
        from backend.explainability.attack_chain import build_sms_attack_chain
        from backend.rules.rule_engine import evaluate_sms
        from backend.rules.sms_rules import extract_entities as extract_sms_entities
        from backend.models.enums import ScamCategory, InputType, Verdict

        risk_result = calculate_final_risk(
            ml_model_score=request.ml_score,
            rule_engine_score=request.rule_score,
            user_context_answers=request.answers,
            safe_signals=request.safe_signals,
            sms_class=request.sms_class,
        )

        # Populate rich evidence, Scam DNA, attack chain, and extracted entities
        rule_result = evaluate_sms(request.message)
        fired_types = [r["type"] for r in rule_result["raw_results"] if r["fired"]]
        evidence = [Evidence(**e) for e in rule_result["evidence"]]
        scam_dna = compute_sms_scam_dna(rule_result["raw_results"])
        attack_chain = build_sms_attack_chain(fired_types)
        sms_entities = extract_sms_entities(request.message)
        extracted_urls = sms_entities.get("urls") or request.extracted_entities.get("urls", [])
        suspicious_terms = rule_result.get("suspicious_terms", [])

        flagged_reasons = list(risk_result["applied_evidence"])
        if rule_result.get("evidence"):
            for ev in rule_result["evidence"][:4]:
                msg = ev.get("detail") or ev.get("indicator")
                if msg and msg not in flagged_reasons:
                    flagged_reasons.append(msg)

        explainability = Explainability(
            flagged_reasons=flagged_reasons,
            rule_score=request.rule_score,
            ml_score=request.ml_score,
            fusion_method="evidence_fusion_with_context",
        )

        # Build recommended actions based on verdict
        actions = []
        verdict_str = risk_result["verdict"]
        if verdict_str in ("HIGH RISK", "CRITICAL"):
            actions.extend([
                "Do NOT click any links in this message.",
                "Do NOT share any OTP, PIN, or password.",
                "Call the Cyber Crime Helpline: 1930.",
                "Report at https://cybercrime.gov.in",
            ])
        elif verdict_str == "SUSPICIOUS":
            actions.extend([
                "Verify independently by calling the official number of the service.",
                "Do not click links in the message.",
                "Do not share personal information.",
            ])
        else:
            if request.sms_class == "OTP_AUTHENTICATION" and request.answers.get("otp_q1", "").upper() == "NO":
                actions.extend([
                    "Do NOT share this OTP with anyone — even if someone calls claiming to be support.",
                    "Check your account security settings for unauthorized login attempts.",
                    "If repeated unexpected OTPs arrive, report to 1930.",
                ])
            else:
                actions.append("No immediate action required. Never share OTPs or PINs with anyone.")

        limitations = [
            "This analysis evaluates message patterns, sender headers, and your context; sender identity cannot be cryptographically verified from text alone.",
            "A LOW RISK verdict is guidance, not a 100% guarantee of safety.",
        ]

        _cat_map = {
            "OTP_AUTHENTICATION": ScamCategory.OTP_CREDENTIAL_PHISHING,
            "BANK_TRANSACTION": ScamCategory.BANKING_KYC_PHISHING,
            "BANK_ALERT_LEGITIMATE": ScamCategory.BANKING_KYC_PHISHING,
            "KYC_SCAM": ScamCategory.BANKING_KYC_PHISHING,
            "UPI_PAYMENT": ScamCategory.PAYMENT_SCAM,
            "DELIVERY_UPDATE": ScamCategory.DELIVERY_SCAM,
            "JOB_SCAM": ScamCategory.JOB_SCAM,
            "INVESTMENT_SCAM": ScamCategory.INVESTMENT_SCAM,
            "PRIZE_LOTTERY_SCAM": ScamCategory.PRIZE_REWARD_SCAM,
            "GOVERNMENT_IMPERSONATION": ScamCategory.IMPERSONATION,
            "DIGITAL_ARREST_SCAM": ScamCategory.IMPERSONATION,
            "LOAN_SCAM": ScamCategory.PAYMENT_SCAM,
            "PHISHING_LINK_SMS": ScamCategory.OTP_CREDENTIAL_PHISHING,
        }
        category = _cat_map.get(request.sms_class, ScamCategory.UNKNOWN)

        verdict_enum = Verdict(verdict_str)
        confidence = min(96, 75 + len(risk_result["applied_evidence"]) * 4)

        report = AnalysisReport(
            analysis_id=request.analysis_id,
            timestamp=datetime.now(timezone.utc),
            input_type=InputType.SMS,
            verdict=verdict_enum,
            risk_score=risk_result["final_score"],
            confidence=confidence,
            category=category,
            evidence=evidence,
            scam_dna=scam_dna,
            attack_chain=attack_chain,
            suspicious_terms=suspicious_terms,
            extracted_urls=extracted_urls,
            recommended_actions=actions,
            model=ModelInfo(
                name="context-aware-pipeline", version="v2", type="fusion"
            ),
            feature_version="v2",
            risk_engine_version="v2",
            explainability=explainability,
            limitations=limitations,
        )
        crud.save_analysis(db, report, raw_content=request.message)
        return report
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/sms/question-types")
def get_question_types():
    """Return a mapping of SMS types to their contextual questions."""
    from backend.analyzers.sms_classifier import SMSClass
    from backend.services.context_engine import generate_context_questions

    mapping = {}
    for sc in SMSClass:
        qs = generate_context_questions(sc, {"company_name": "Example"})
        mapping[sc.value] = qs
    return mapping
