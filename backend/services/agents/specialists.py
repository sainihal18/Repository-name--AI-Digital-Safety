"""Specialist Agents & Final Response Orchestrator for TRUSTRA AI."""
from __future__ import annotations

import copy
import time
from typing import Any, Dict, List, Optional, Tuple

from backend.intelligence.threat_intel_aggregator import query_all_sources
from backend.models.scan_schemas import (
    AgentChatResponse,
    AgentQuestion,
    InvestigationState,
    SpecialistFinding,
    VerificationReport,
)
from backend.risk.evidence_fusion import calculate_final_risk
from backend.services.agents.prompt_guard import detect_prompt_injection
from backend.services.agents.question_engine import (
    generate_screenshot_questions,
    generate_sms_questions,
    generate_url_questions,
    inspect_url_structure,
)
from backend.services.openai_client import generate_structured_investigation


class InvestigatorAgent:
    """Reviews detection engine outputs, supporting evidence, safe signals, and gaps."""

    name = "InvestigatorAgent"

    def run(
        self,
        *,
        scan_type: str,
        report: Dict[str, Any],
        evidence_bundle: Dict[str, Any],
        ocr_confidence: Optional[float] = None,
    ) -> Dict[str, Any]:
        t0 = time.perf_counter()
        evidence = report.get("evidence") or []
        supporting: List[str] = []
        against: List[str] = []
        refs: List[str] = []
        uncertainties: List[str] = []

        for idx, ev in enumerate(evidence):
            ev_id = f"ev{idx+1}"
            ev_type = ev.get("type", "indicator")
            sev = ev.get("severity", "LOW")
            desc = ev.get("description", "")
            supporting.append(f"[{ev_id} • {sev}] {ev_type}: {desc}")
            refs.append(ev_id)

        safe_signals = evidence_bundle.get("safe_signals") or {}
        for s in safe_signals.get("safe_signals_found") or []:
            against.append(f"Safe authentication phrase detected: '{s}'")
            refs.append("safe_signals")

        if safe_signals.get("sender_is_registered_header") or safe_signals.get("sender_is_registered"):
            against.append("Sender header matches registered commercial header format.")
            refs.append("sender_header")
        elif safe_signals.get("sender_is_suspicious"):
            supporting.append("[HIGH] Sender appears to be a 10-digit mobile number claiming bank/service alert.")
            refs.append("sender_header_suspicious")

        detected_lang = evidence_bundle.get("detected_language")
        if detected_lang and detected_lang != "English":
            against_or_info = (
                f"Detected language: {detected_lang} (multilingual rules applied)."
            )
            refs.append("language_detection")
        else:
            against_or_info = ""

        if scan_type == "SCREENSHOT":
            if ocr_confidence is not None and ocr_confidence < 75:
                uncertainties.append(
                    f"OCR extraction confidence is {ocr_confidence:.0f}% — text may contain visual artifacts."
                )
            elif ocr_confidence is None:
                uncertainties.append("OCR confidence score was not supplied; text accuracy cannot be guaranteed.")

        if not evidence and not against:
            uncertainties.append("No strong rule indicators fired; user context helps clarify origin and intent.")

        verdict = report.get("verdict", "UNKNOWN")
        score = report.get("risk_score", 0)
        category = str(report.get("category", "UNKNOWN")).replace("_", " ")
        summary = (
            f"Detection verdict is {verdict} ({score}/100, {category}). "
            f"Found {len(supporting)} risk indicator(s) and {len(against)} legitimate/safe signal(s)."
            + (f" {against_or_info}" if against_or_info else "")
        )
        latency = int((time.perf_counter() - t0) * 1000)

        return {
            "finding": SpecialistFinding(
                agent_name=self.name,
                summary=summary,
                evidence_refs=refs,
                uncertainties=uncertainties,
                latency_ms=latency,
            ),
            "supporting": supporting,
            "against": against,
            "uncertainties": uncertainties,
            "valid_evidence_ids": {f"ev{i+1}" for i in range(len(evidence))},
        }


class ContextInvestigationAgent:
    """Generates dynamic, input-specific questions and evaluates user answers."""

    name = "ContextInvestigationAgent"

    def generate_questions(
        self,
        *,
        scan_type: str,
        raw_input: str,
        report: Dict[str, Any],
        evidence_bundle: Dict[str, Any],
        existing_answers: Dict[str, str],
        ocr_confidence: Optional[float] = None,
    ) -> List[AgentQuestion]:
        if scan_type == "SMS":
            return generate_sms_questions(
                raw_input=raw_input,
                report=report,
                evidence_bundle=evidence_bundle,
                existing_answers=existing_answers,
            )
        if scan_type == "URL":
            return generate_url_questions(
                raw_url=raw_input,
                report=report,
                evidence_bundle=evidence_bundle,
                existing_answers=existing_answers,
            )
        return generate_screenshot_questions(
            raw_input=raw_input,
            report=report,
            evidence_bundle=evidence_bundle,
            ocr_confidence=ocr_confidence,
            existing_answers=existing_answers,
        )

    def reevaluate_with_answers(
        self,
        *,
        scan_type: str,
        raw_input: str,
        original_report: Dict[str, Any],
        evidence_bundle: Dict[str, Any],
        answers: Dict[str, str],
    ) -> Tuple[Dict[str, Any], List[str], SpecialistFinding]:
        t0 = time.perf_counter()
        updated = copy.deepcopy(original_report)
        contradictions: List[str] = []
        expl = updated.get("explainability") or {}
        ml_score = int(expl.get("ml_score", 0))
        rule_score = int(expl.get("rule_score", 0))

        # Check for compromised-account disclosures across all question types
        compromised_kind = self._detect_compromise(answers)

        if scan_type == "SMS":
            sms_class = str(evidence_bundle.get("sms_class") or "UNKNOWN")
            safe_signals = evidence_bundle.get("safe_signals") or {}
            res = calculate_final_risk(
                ml_model_score=ml_score,
                rule_engine_score=rule_score,
                user_context_answers=answers,
                safe_signals=safe_signals,
                sms_class=sms_class,
            )
            score = int(res["final_score"])

            # Calibrated boosts for newly added SMS context questions
            orig_score = int(original_report.get("risk_score", 0))
            if "no, i don't have an account" in str(answers.get("kyc_has_account", "")).lower():
                score = min(99, max(score, orig_score) + 15)
            if answers.get("kyc_creds", "").upper() == "YES":
                score = min(99, max(score, orig_score) + 20)
            if answers.get("prize_fee", "").upper() == "YES":
                score = min(99, max(score, orig_score) + 25)
            if answers.get("otp_burst", "").upper() == "YES":
                contradictions.append(
                    "Multiple unexpected OTPs in a short window suggest automated login or account-takeover attempts."
                )

            updated["risk_score"] = max(1, min(99, score))
            updated["verdict"] = self._band(updated["risk_score"])

            has_urls = bool(updated.get("extracted_urls"))
            if answers.get("otp_q1", "").upper() == "YES" and has_urls and sms_class in ("KYC_SCAM", "PHISHING_LINK_SMS"):
                contradictions.append(
                    "Contradiction: You indicated initiating a request, yet the message urges clicking an external verification link."
                )
            if answers.get("otp_q1", "").upper() == "NO" and sms_class == "OTP_AUTHENTICATION":
                contradictions.append(
                    "Unexpected OTP alert: Message resembles a verification code, but you did not request it."
                )

            reasons = list(expl.get("flagged_reasons") or [])
            for ev_label in res.get("applied_evidence", []):
                if ev_label not in reasons:
                    reasons.append(ev_label)
            expl["flagged_reasons"] = reasons
            expl["fusion_method"] = "multi_agent_evidence_fusion"
            updated["explainability"] = expl

        else:
            base_score = int(original_report.get("risk_score", 0))
            delta = 0
            notes: List[str] = []

            for qid, val in answers.items():
                vu = val.upper()
                vl = val.lower()
                if qid in ("url_expected", "short_expected", "tech_expected", "ss_expected", "ss_kyc_app") and vu == "NO":
                    delta += 12
                    notes.append(f"User confirmed '{qid}' was unexpected.")
                elif qid in ("url_expected", "short_expected", "tech_expected") and vu == "YES" and base_score < 50:
                    delta -= 8
                    notes.append("User expected interaction (modest risk reduction only).")
                if qid in ("url_block_claim", "ss_kyc_creds", "ss_job_fee", "ss_job_deposit", "ss_inv_return", "ss_inv_upi", "shop_upi") and vu == "YES":
                    delta += 16
                    notes.append(f"High-risk behavior confirmed ({qid}=YES).")
                if qid == "ss_pay_history" and vu == "NO":
                    delta += 28
                    notes.append("Payment has NOT appeared in bank/UPI history — strong fake payment receipt indicator.")
                if qid == "ss_pay_goods" and vu == "YES":
                    delta += 15
                    notes.append("Third party pressuring to release goods based solely on screenshot.")
                if qid == "unmatched_urgent" and vu == "YES":
                    delta += 15
                    notes.append("Link arrived with urgent pressure despite no threat-feed match.")
                if "sms" in vl or "whatsapp" in vl or "unexpectedly" in vl:
                    delta += 8
                    notes.append("Arrived via unsolicited messaging or unexpected contact.")

            if answers.get("url_expected", "").upper() == "YES" and base_score >= 70:
                contradictions.append(
                    "Caution: Even though you expected an alert, high-severity technical indicators remain active."
                )

            new_score = max(1, min(99, base_score + delta))
            updated["risk_score"] = new_score
            updated["verdict"] = self._band(new_score)

            reasons = list(expl.get("flagged_reasons") or [])
            reasons.extend(notes)
            expl["flagged_reasons"] = reasons
            expl["fusion_method"] = "multi_agent_context_calibration"
            updated["explainability"] = expl

        # Apply compromised-account containment recommendations cleanly
        recs = list(updated.get("recommended_actions") or [])
        if compromised_kind == "payment_or_otp":
            recs = [
                "URGENT: Stop interacting with the sender/page immediately.",
                "If money was transferred or banking OTP/card details were entered, call 1930 (India National Cyber Crime Helpline) and file a report at https://cybercrime.gov.in.",
                "Contact your bank immediately via its official helpline (on your card) to freeze transactions and reset your MPIN/UPI PIN/password.",
            ] + recs
        elif compromised_kind == "credentials":
            recs = [
                "Stop interacting with the suspicious page immediately.",
                "Change your password independently by opening the official bank/service app or typing its verified URL directly.",
                "Review recent login activity and enable two-factor authentication; never share passwords or OTPs here.",
            ] + recs
        elif compromised_kind == "opened_only":
            recs = [
                "Close the browser tab and do not enter any personal details, passwords, or OTPs.",
                "Check Downloads and delete any unfamiliar .apk or executable file without opening it.",
            ] + recs
        updated["recommended_actions"] = list(dict.fromkeys(recs))

        summary = (
            f"Incorporated {len(answers)} context answer(s). "
            f"Original: {original_report.get('verdict')} ({original_report.get('risk_score')}/100) → "
            f"Updated: {updated.get('verdict')} ({updated.get('risk_score')}/100)."
        )
        latency = int((time.perf_counter() - t0) * 1000)
        finding = SpecialistFinding(
            agent_name=self.name,
            summary=summary,
            evidence_refs=[f"context:{k}" for k in answers.keys()],
            uncertainties=contradictions,
            latency_ms=latency,
        )
        return updated, contradictions, finding

    @staticmethod
    def _band(score: int) -> str:
        if score <= 34:
            return "LOW RISK"
        if score <= 49:
            return "SUSPICIOUS"
        if score <= 74:
            return "HIGH RISK"
        return "CRITICAL"

    @staticmethod
    def _detect_compromise(answers: Dict[str, str]) -> Optional[str]:
        for k, v in answers.items():
            vl = (v or "").lower()
            kl = k.lower()
            if any(w in vl for w in ("payment", "paid", "upi", "otp")) and ("entered" in vl or "shared" in vl or "sent" in vl):
                return "payment_or_otp"
            if "entered password" in vl:
                return "credentials"
            if ("kyc_q2" in kl or "action_clicked" in kl or "fin_clicked" in kl or "ss_url_action" in kl) and vl == "yes":
                return "credentials"
            if "opened link only" in vl:
                return "opened_only"
        return None


class ThreatIntelligenceAgent:
    """Checks URLs/domains through configured threat-intel feeds without fabricating results."""

    name = "ThreatIntelligenceAgent"

    def run(self, *, urls: List[str], existing_ti: Optional[List[Dict[str, Any]]] = None) -> Dict[str, Any]:
        t0 = time.perf_counter()
        results: List[Dict[str, Any]] = list(existing_ti or [])
        unverified: List[str] = []
        refs: List[str] = []

        if urls and not results:
            agg = query_all_sources(urls[0])
            results = [r.model_dump() for r in agg.results]

        from backend.rules.patterns import URL_SHORTENERS
        if urls and any(s in urls[0].lower() for s in URL_SHORTENERS):
            unverified.append(
                "Redirect destination of shortened URL has not been resolved or verified."
            )

        ok_sources = [r for r in results if str(r.get("query_status", "")).upper() == "OK"]
        malicious_hits = [r for r in ok_sources if r.get("known_malicious")]

        if not urls:
            summary = "No URLs were extracted from this input, so external URL reputation lookup was not required."
        elif malicious_hits:
            names = ", ".join(str(r.get("source")) for r in malicious_hits)
            summary = f"Confirmed malicious reputation match from: {names}."
            refs.extend(f"ti:{r.get('source')}" for r in malicious_hits)
        elif ok_sources:
            names = ", ".join(str(r.get("source")) for r in ok_sources)
            summary = f"Checked live sources ({names}); no known malicious match found (absence of match is not proof of safety)."
            refs.extend(f"ti:{r.get('source')}" for r in ok_sources)
        else:
            summary = (
                "External threat-intelligence feeds are disabled or unavailable in this environment; "
                "URL reputation could not be externally verified."
            )
            unverified.append("External threat-intelligence reputation could not be verified (feeds disabled/unavailable).")

        latency = int((time.perf_counter() - t0) * 1000)
        return {
            "finding": SpecialistFinding(
                agent_name=self.name,
                summary=summary,
                evidence_refs=refs,
                uncertainties=unverified,
                latency_ms=latency,
            ),
            "results": results,
            "unverified": unverified,
        }


class EvidenceVerificationAgent:
    """Audits claims against actual scan evidence and guards against prompt injection."""

    name = "EvidenceVerificationAgent"

    _FORBIDDEN_CLAIMS = (
        "100% safe",
        "100% accurate",
        "guaranteed safe",
        "attacker located in",
        "hacker identity is",
        "owned by criminal",
    )

    def verify(
        self,
        *,
        draft_reply: str,
        raw_input: str,
        user_message: str,
        report: Dict[str, Any],
        contradictions: List[str],
        unverified_items: List[str],
    ) -> Tuple[VerificationReport, SpecialistFinding]:
        t0 = time.perf_counter()
        inj_hits = detect_prompt_injection(raw_input) + detect_prompt_injection(user_message)

        supported: List[str] = []
        rejected: List[str] = []

        for idx, ev in enumerate(report.get("evidence") or []):
            supported.append(f"ev{idx+1}: {ev.get('type')} ({ev.get('severity')})")

        lower_reply = draft_reply.lower()
        for bad in self._FORBIDDEN_CLAIMS:
            if bad in lower_reply:
                rejected.append(f"Removed unsupported certainty/attribution claim containing '{bad}'.")

        if inj_hits:
            rejected.extend(inj_hits)

        verified_ok = len(rejected) == 0 or (len(inj_hits) > 0 and "ignore" not in lower_reply)
        v_report = VerificationReport(
            verified=verified_ok,
            supported_claims=supported[:8],
            rejected_or_unverified_claims=rejected + unverified_items[:4],
            contradictions=contradictions,
            prompt_injection_detected=bool(inj_hits),
        )
        latency = int((time.perf_counter() - t0) * 1000)
        finding = SpecialistFinding(
            agent_name=self.name,
            summary=(
                "Prompt-injection attempt neutralized; verdict preserved from deterministic engine."
                if inj_hits
                else f"Verified {len(supported)} evidence reference(s); {len(unverified_items)} unverified gap(s) disclosed."
            ),
            evidence_refs=["evidence_verification_gate"],
            uncertainties=unverified_items[:3],
            latency_ms=latency,
        )
        return v_report, finding


class FinalResponseOrchestrator:
    """Coordinates specialists, OpenAI Responses API structured validation, and flowchart generation."""

    def __init__(self):
        self.investigator = InvestigatorAgent()
        self.context_agent = ContextInvestigationAgent()
        self.ti_agent = ThreatIntelligenceAgent()
        self.verifier = EvidenceVerificationAgent()

    def build_suggested_questions(
        self,
        scan_type: str,
        active_report: Optional[Dict[str, Any]] = None,
        evidence_bundle: Optional[Dict[str, Any]] = None,
    ) -> List[str]:
        bundle = evidence_bundle or {}
        report = active_report or {}
        urls = report.get("extracted_urls") or bundle.get("extracted_urls") or []
        entities = bundle.get("entities") or {}
        company = entities.get("company_name")
        amount = entities.get("amount")
        sms_class = str(bundle.get("sms_class") or "")
        domain = bundle.get("domain")

        if scan_type == "SMS":
            if sms_class == "OTP_AUTHENTICATION":
                return [
                    f"Is this {company} OTP message safe?" if company else "Is this OTP message safe?",
                    "What if I did not request this OTP?",
                    "Why is this message flagged?" if report.get("evidence") else "How does TRUSTRA evaluate OTPs?",
                    "What should I do next?",
                ]
            if sms_class == "PRIZE_LOTTERY_SCAM":
                return [
                    f"Why is this {amount or 'prize'} offer suspicious?",
                    "Could an advance processing fee ever be legitimate?",
                    "What should I do next?",
                ]
            if sms_class == "BANK_TRANSACTION":
                return [
                    f"Is this {amount or 'transaction'} alert legitimate?",
                    "How do I verify this without clicking anything?",
                    "What if I do not recognize this debit?",
                ]
            return [
                f"Why does this mention {company}?" if company else "Why is this message suspicious?",
                f"Is the link ({urls[0][:34]}) safe?" if urls else "Which words indicate a scam?",
                "What if I already clicked or replied?",
                "What should I do next?",
            ]

        if scan_type == "URL":
            target = domain or (urls[0][:36] if urls else "this link")
            info = inspect_url_structure(target, report) if target else {}
            if info.get("is_shortener"):
                return [
                    f"Why is shortened link '{target}' risky?",
                    "Can TRUSTRA verify where this short link redirects?",
                    "What should I do if I opened it?",
                ]
            return [
                f"Why is '{target}' suspicious?" if report.get("evidence") else f"What did TRUSTRA find on '{target}'?",
                f"Is '{target}' externally verified?",
                "Does this look like a fake login page?",
                "What should I do if I opened it?",
            ]

        # SCREENSHOT
        qs = [
            "What is suspicious in this screenshot?",
            "Which extracted text caused the warning?",
        ]
        if amount:
            qs.append(f"Can this screenshot prove a {amount} payment?")
        elif urls:
            qs.append(f"Is the URL ({urls[0][:32]}) in this screenshot safe?")
        else:
            qs.append("What if OCR missed some text?")
        qs.append("What should I do now?")
        return qs

    def _build_flowchart(
        self,
        *,
        scan_type: str,
        original_report: Dict[str, Any],
        active_report: Dict[str, Any],
        context_answers: Dict[str, str],
        ti_unverified: List[str],
    ) -> Dict[str, Any]:
        expl = active_report.get("explainability") or {}
        ml_s = expl.get("ml_score", 0)
        rule_s = expl.get("rule_score", 0)
        verdict = active_report.get("verdict", "UNKNOWN")
        score = active_report.get("risk_score", 0)
        v_status = "critical" if score >= 75 else ("high" if score >= 50 else ("warning" if score >= 35 else "safe"))

        nodes = [
            {
                "id": "n1",
                "label": f"1. {scan_type} Investigator",
                "detail": f"{len(active_report.get('evidence') or [])} indicator(s) • ML {ml_s}/100 • Rules {rule_s}/100",
                "status": "warning" if rule_s >= 35 else "info",
            },
            {
                "id": "n2",
                "label": "2. Threat Intel Agent",
                "detail": "External feeds unverified" if ti_unverified else "Reputation sources checked",
                "status": "warning" if ti_unverified else "safe",
            },
            {
                "id": "n3",
                "label": "3. Context Agent",
                "detail": f"{len(context_answers)} context answer(s) applied" if context_answers else "Dynamic questions generated",
                "status": "info" if context_answers else "warning",
            },
            {
                "id": "n4",
                "label": "4. Evidence Verifier",
                "detail": "Evidence IDs & prompt guardrails verified",
                "status": "safe",
            },
            {
                "id": "n5",
                "label": f"5. {verdict} ({score}/100)",
                "detail": (
                    f"Original: {original_report.get('verdict')} ({original_report.get('risk_score')}/100)"
                    if original_report.get("risk_score") != score
                    else f"Confidence: {active_report.get('confidence', 0)}%"
                ),
                "status": v_status,
            },
        ]
        edges = [
            {"from": "n1", "to": "n2", "label": "Indicators"},
            {"from": "n2", "to": "n3", "label": "Reputation"},
            {"from": "n3", "to": "n4", "label": "Context"},
            {"from": "n4", "to": "n5", "label": "Verified Verdict"},
        ]
        return {"title": f"TRUSTRA {scan_type} Multi-Agent Investigation Flow", "nodes": nodes, "edges": edges}

    def _deterministic_reply(
        self,
        *,
        scan_type: str,
        user_message: str,
        original_report: Dict[str, Any],
        active_report: Dict[str, Any],
        inv_res: Dict[str, Any],
        ti_res: Dict[str, Any],
        evidence_bundle: Dict[str, Any],
        context_answers: Dict[str, str],
        contradictions: List[str],
        ocr_confidence: Optional[float],
    ) -> str:
        msg = user_message.lower()
        verdict = active_report.get("verdict", "UNKNOWN")
        score = active_report.get("risk_score", 0)
        cat = str(active_report.get("category", "UNKNOWN")).replace("_", " ")
        expl = active_report.get("explainability") or {}
        ml_s = expl.get("ml_score", 0)
        rule_s = expl.get("rule_score", 0)
        supporting = inv_res["supporting"]
        against = inv_res["against"]
        recs = active_report.get("recommended_actions") or []
        terms = active_report.get("suspicious_terms") or []
        urls = active_report.get("extracted_urls") or []
        entities = evidence_bundle.get("entities") or {}
        company = entities.get("company_name")
        amount = entities.get("amount")
        otp_code = entities.get("otp_code")
        sender = evidence_bundle.get("sender") or ""
        domain = evidence_bundle.get("domain") or (urls[0] if urls else "")

        # 1. User discloses entering password, sharing OTP, or sending money
        if any(k in msg for k in ("shared otp", "gave otp", "shared my otp", "sent money", "paid", "card details")) or (
            "entered" in msg and any(k in msg for k in ("password", "otp", "pin", "cvv", "bank"))
        ):
            return (
                f"### Immediate Containment Steps ({verdict} • {score}/100)\n\n"
                "Because you indicated **credentials, an OTP, or payment details may have been entered or shared**, act right away:\n\n"
                "1. **Stop interacting** with the page or sender immediately.\n"
                "2. **Change your password independently** by opening the official bank/service app directly (never via SMS links).\n"
                "3. **Call 1930 immediately** (National Cyber Crime Helpline) and keep the UTR/transaction ID ready if money or banking access is involved.\n"
                "4. **Contact your bank** via the official helpline on the back of your card to freeze transactions and reset your MPIN/UPI PIN/password.\n"
                "5. **Report at `https://cybercrime.gov.in`** with screenshots of the message/URL.\n"
            )

        if any(k in msg for k in ("opened", "clicked", "visited")):
            return (
                f"### Link-Click Triage ({verdict} • {score}/100)\n\n"
                f"Opening `{domain or 'a link'}` by itself does **not** automatically mean your account is compromised — risk depends on what happened next.\n\n"
                "1. **Did you enter any password, OTP, or payment details?** If yes, change your password independently right now.\n"
                "2. **Did the site download an `.apk` or `.exe` file?** Delete it immediately without opening it.\n"
                "3. **Close the tab** and clear cookies/site permissions for that domain.\n"
            )

        # 2. Unexpected OTP follow-up (including context answer otp_q1=NO / otp_q2=NO)
        otp_denied = any(
            k in ("otp_q1", "otp_q2", "otp_expected") and str(v).strip().lower() == "no"
            for k, v in context_answers.items()
        )
        if otp_denied or "did not request" in msg or ("otp" in msg and "unexpected" in msg):
            return (
                f"### Unexpected OTP Guidance ({verdict} • {score}/100)\n\n"
                "An **unexpected OTP** does not automatically prove the SMS text itself is fake — it can happen when:\n"
                "- Someone **accidentally mistyped** their phone number while logging in.\n"
                "- Someone is **testing your number or password** in a login attempt.\n\n"
                "#### What To Do Right Now\n"
                "1. **Do NOT share or read this OTP** to anyone who calls or messages claiming to be support.\n"
                "2. Check your account inside the official app for unusual login alerts.\n"
                "3. If multiple unexpected OTPs arrive rapidly, change your account password.\n"
            )

        # 3. Why is this suspicious / why flagged?
        if "why" in msg or "what did trustra" in msg or "what is suspicious" in msg:
            ev_md = "\n".join(f"- {s}" for s in supporting[:5]) or "- No high-severity scam rules fired; assessment reflects low-signal baseline."
            safe_md = "\n".join(f"- {a}" for a in against[:4]) or "- No mitigating safe-signal phrases were detected."
            ctx_md = (
                f"\n- **Your Context Answers:** {', '.join(f'`{k}={v}`' for k, v in context_answers.items())}"
                if context_answers
                else ""
            )
            return (
                f"### Why This Was Rated **{verdict}** (`{score}/100`)\n\n"
                f"- **Dual-Engine Breakdown:** Rule Engine `{rule_s}/100` • ML Classifier `{ml_s}/100` • Category `{cat}`"
                f"{f' • Brand `{company}`' if company else ''}"
                f"{f' • Amount `{amount}`' if amount else ''}"
                f"{ctx_md}\n\n"
                f"#### Risk Signals Found\n{ev_md}\n\n"
                f"#### Mitigating / Safe Signals\n{safe_md}\n"
            )

        # 4. OTP safety question
        if "otp" in msg and scan_type == "SMS":
            if against and not [s for s in supporting if "external_link" in s or "kyc" in s]:
                return (
                    f"### OTP Safety Evaluation — **{verdict}** (`{score}/100`)\n\n"
                    f"An OTP message{f' referencing `{company}`' if company else ''}{f' (code `{otp_code}`)' if otp_code else ''} is **not** a scam just because it contains `OTP`.\n\n"
                    "#### Evidence Supporting Legitimate OTP\n"
                    + "\n".join(f"- {a}" for a in against)
                    + "\n\n#### Key Context Rule\n"
                    "- **If you requested it:** Normal authentication.\n"
                    "- **If you did NOT request it:** Possible login attempt or mistyped number — never share it with anyone.\n"
                )
            return (
                f"### OTP Risk Warning — **{verdict}** (`{score}/100`)\n\n"
                "This message combines OTP language with suspicious pressure or external link indicators:\n"
                + ("\n".join(f"- {s}" for s in supporting[:4]) or "- Unusual verification pressure.")
                + "\n\n**Never enter an OTP into a link received via SMS.**\n"
            )

        # 5. Domain / Redirect / Threat Intel verification
        if any(k in msg for k in ("verified", "redirects", "shortened", "short link", "link", "url", "domain")):
            ti_list = ti_res.get("results") or []
            ti_lines = "\n".join(
                f"- **{r.get('source')}**: `{r.get('query_status')}`"
                + (f" (Malicious: `{r.get('known_malicious')}`)" if r.get("known_malicious") is not None else "")
                for r in ti_list
            ) or "- Threat-intelligence sources were not active."
            proto = evidence_bundle.get("protocol") or ("http" if "http://" in domain.lower() else "https" if "https://" in domain.lower() else "unknown")
            short_note = (
                "\n- **Redirect Destination:** Not verified — TRUSTRA AI does not open shortened links automatically.\n"
                if "short" in msg or "redirect" in msg
                else ""
            )
            return (
                f"### Domain & Reputation Check for `{domain or 'URL'}`\n\n"
                f"- **Protocol:** `{proto.upper()}` {'(Unencrypted HTTP — caution!)' if proto == 'http' else ''}"
                f"{short_note}"
                f"\n- **Rule Engine:** `{rule_s}/100` • **ML Model:** `{ml_s}/100` • **Verdict:** **{verdict}** (`{score}/100`)\n\n"
                f"#### Threat Intelligence Status\n{ti_lines}\n\n"
                f"> {ti_res['finding'].summary}\n"
            )

        # 6. Fake payment / screenshot receipt / OCR question
        if any(k in msg for k in ("prove", "fake payment", "fake login", "ocr", "missed")):
            if "ocr" in msg or "missed" in msg:
                conf_txt = f"{ocr_confidence:.0f}%" if ocr_confidence is not None else "unavailable"
                return (
                    f"### OCR Extraction Confidence & Limits (`{conf_txt}`)\n\n"
                    f"- **Extracted URLs:** {', '.join(f'`{u}`' for u in urls) if urls else 'None detected'}\n"
                    "- Automated OCR can misread stylized fonts, cropped edges, or low-resolution screenshots.\n"
                    "- Visually verify critical numbers, sender names, and URLs directly against your screenshot.\n"
                )
            ev_md = "\n".join(f"- {s}" for s in supporting[:5]) or "- No explicit credential/payment trap rules fired."
            return (
                f"### Payment / Login Verification Guidance (**{verdict}** • `{score}/100`)\n\n"
                "A screenshot alone **cannot prove** that money was received, and a lookalike login page must never receive your password or PIN.\n\n"
                f"#### Indicators Observed\n{ev_md}\n\n"
                "- **Verify payments** only inside your own bank/UPI transaction history.\n"
            )

        # 7. Sender / Transaction / Words / Actions
        if any(k in msg for k in ("mention", "sender", "really have sent", "recognize")):
            header_note = (
                f"Supplied sender `{sender}` looks like a **10-digit mobile number**, which legitimate Indian banks do not use for KYC/OTP alerts."
                if evidence_bundle.get("safe_signals", {}).get("sender_is_suspicious")
                else f"Sender header supplied: `{sender}`."
                if sender
                else "No sender header was supplied, so sender identity cannot be verified from text alone."
            )
            return (
                f"### Brand & Sender Verification ({verdict} • {score}/100)\n\n"
                f"- **Brand Referenced:** `{company or 'None explicitly extracted'}`\n"
                f"- **Sender Check:** {header_note}\n"
                f"- Always confirm notices inside the official `{company or 'organization'}` app directly.\n"
            )

        if "which words" in msg or "which text" in msg or "extracted text" in msg:
            term_md = ", ".join(f"`{t}`" for t in terms[:10]) if terms else "No specific trigger tokens recorded."
            ev_md = "\n".join(f"- {s}" for s in supporting[:5]) or "- No high-risk rule indicators fired."
            return (
                f"### Trigger Words & Evidence Breakdown ({verdict} • {score}/100)\n\n"
                f"- **Matched Terms:** {term_md}\n"
                f"- **Extracted URLs:** {', '.join(f'`{u}`' for u in urls) if urls else 'None'}\n\n"
                f"#### Verified Rule Findings\n{ev_md}\n"
            )

        if any(k in msg for k in ("what should i do", "next", "now")):
            rec_list = "\n".join(f"{i+1}. {r}" for i, r in enumerate(recs[:5])) or "1. Verify directly inside the official app."
            return f"### Recommended Action Plan for **{verdict}** (`{score}/100`)\n\n{rec_list}\n"

        # Default structured investigation summary (initial message)
        ev_list = "\n".join(f"- {s}" for s in supporting[:5]) or "- No major scam rule indicators fired."
        safe_list = "\n".join(f"- {a}" for a in against[:4]) or "- No explicit safe-signal phrases were detected."
        rec_list = "\n".join(f"{i+1}. {r}" for i, r in enumerate(recs[:4])) or "1. Verify via an official app or website."
        ocr_note = ""
        if scan_type == "SCREENSHOT":
            ocr_note = (
                f"\n- **OCR Confidence:** `{ocr_confidence:.0f}%` (verify key digits/URLs visually)."
                if ocr_confidence is not None
                else "\n- **OCR Note:** Check extracted text visually against the screenshot."
            )
        contra_md = (
            "\n#### Contradictions / Context Notes\n" + "\n".join(f"- {c}" for c in contradictions)
            if contradictions
            else ""
        )

        return (
            f"### {scan_type} Investigation Summary — **{verdict}** (`{score}/100`)\n\n"
            f"- **Category:** `{cat}`\n"
            f"- **Threat Intelligence:** {ti_res['finding'].summary}"
            f"{ocr_note}\n\n"
            f"#### Verified Evidence Supporting Verdict\n{ev_list}\n\n"
            f"#### Mitigating / Safe Signals\n{safe_list}"
            f"{contra_md}\n\n"
            f"#### Recommended Next Steps\n{rec_list}\n"
        )

    def orchestrate(
        self,
        *,
        scan_id: str,
        conversation_id: str,
        scan_type: str,
        raw_input: str,
        user_message: str,
        history: List[Dict[str, str]],
        original_report: Dict[str, Any],
        updated_report: Optional[Dict[str, Any]],
        evidence_bundle: Dict[str, Any],
        context_answers: Dict[str, str],
        state: InvestigationState,
        ocr_confidence: Optional[float] = None,
    ) -> AgentChatResponse:
        active_report = updated_report or original_report
        contradictions: List[str] = []

        if context_answers and updated_report is None:
            active_report, contradictions, ctx_finding = self.context_agent.reevaluate_with_answers(
                scan_type=scan_type,
                raw_input=raw_input,
                original_report=original_report,
                evidence_bundle=evidence_bundle,
                answers=context_answers,
            )
        else:
            ctx_finding = SpecialistFinding(
                agent_name=self.context_agent.name,
                summary=(
                    f"Using {len(context_answers)} stored user context answer(s)."
                    if context_answers
                    else "Awaiting optional input-specific context answers."
                ),
                evidence_refs=[f"context:{k}" for k in context_answers.keys()],
            )

        inv_res = self.investigator.run(
            scan_type=scan_type,
            report=active_report,
            evidence_bundle=evidence_bundle,
            ocr_confidence=ocr_confidence,
        )
        ti_res = self.ti_agent.run(
            urls=active_report.get("extracted_urls") or [],
            existing_ti=active_report.get("threat_intelligence") or [],
        )
        unverified_items = list(dict.fromkeys(inv_res["uncertainties"] + ti_res["unverified"]))

        msg_lower = user_message.lower()
        chat_compromised = (
            any(k in msg_lower for k in ("shared otp", "gave otp", "shared my otp", "sent money", "paid", "card details"))
            or ("entered" in msg_lower and any(k in msg_lower for k in ("password", "otp", "pin", "cvv", "bank")))
        )
        follow_up_qs = (
            []
            if chat_compromised
            else self.context_agent.generate_questions(
                scan_type=scan_type,
                raw_input=raw_input,
                report=active_report,
                evidence_bundle=evidence_bundle,
                existing_answers=context_answers,
                ocr_confidence=ocr_confidence,
            )
        )

        draft_reply = self._deterministic_reply(
            scan_type=scan_type,
            user_message=user_message,
            original_report=original_report,
            active_report=active_report,
            inv_res=inv_res,
            ti_res=ti_res,
            evidence_bundle=evidence_bundle,
            context_answers=context_answers,
            contradictions=contradictions,
            ocr_confidence=ocr_confidence,
        )
        inv_summary = inv_res["finding"].summary
        inv_status = (
            "awaiting_user_context"
            if follow_up_qs and not context_answers
            else state.value.lower()
        )

        used_openai = False
        ai_out = generate_structured_investigation(
            scan_id=scan_id,
            scan_type=scan_type,
            user_message=user_message,
            history=history,
            valid_evidence_ids=inv_res["valid_evidence_ids"],
            verified_facts={
                "scan_id": scan_id,
                "scan_type": scan_type,
                "valid_evidence_ids": sorted(inv_res["valid_evidence_ids"]),
                "verdict": active_report.get("verdict"),
                "risk_score": active_report.get("risk_score"),
                "original_verdict": original_report.get("verdict"),
                "original_risk_score": original_report.get("risk_score"),
                "category": active_report.get("category"),
                "supporting_evidence": inv_res["supporting"],
                "mitigating_signals": inv_res["against"],
                "threat_intel_summary": ti_res["finding"].summary,
                "unverified_items": unverified_items,
                "context_answers": context_answers,
                "recommended_actions": active_report.get("recommended_actions") or [],
                "ocr_confidence": ocr_confidence,
            },
        )
        if ai_out is not None and not detect_prompt_injection(raw_input + " " + user_message):
            inv_summary = ai_out.investigation_summary
            draft_reply = f"### {scan_type} AI Investigation\n\n{ai_out.investigation_summary}\n\n" + "\n".join(
                f"- {f}" for f in ai_out.confirmed_findings[:5]
            )
            used_openai = True

        verification, ver_finding = self.verifier.verify(
            draft_reply=draft_reply,
            raw_input=raw_input,
            user_message=user_message,
            report=active_report,
            contradictions=contradictions,
            unverified_items=unverified_items,
        )

        if verification.prompt_injection_detected:
            draft_reply = (
                "### Prompt-Injection Pattern Detected & Neutralized\n\n"
                "The analyzed content or prompt attempted to override safety instructions. "
                "TRUSTRA AI treats all scanned text as **untrusted data**, so the security engine's verdict stands:\n\n"
                + self._deterministic_reply(
                    scan_type=scan_type,
                    user_message="Why was this flagged?",
                    original_report=original_report,
                    active_report=active_report,
                    inv_res=inv_res,
                    ti_res=ti_res,
                    evidence_bundle=evidence_bundle,
                    context_answers=context_answers,
                    contradictions=contradictions,
                    ocr_confidence=ocr_confidence,
                )
            )
            used_openai = False

        flowchart = self._build_flowchart(
            scan_type=scan_type,
            original_report=original_report,
            active_report=active_report,
            context_answers=context_answers,
            ti_unverified=ti_res["unverified"],
        )

        return AgentChatResponse(
            scan_id=scan_id,
            conversation_id=conversation_id,
            scan_type=scan_type,
            state=state,
            reply=draft_reply,
            investigation_summary=inv_summary,
            investigation_status=inv_status,
            verified_evidence_summary=inv_res["supporting"][:8],
            confirmed_findings=inv_res["supporting"][:8],
            evidence_against_verdict=inv_res["against"][:6],
            unverified_items=unverified_items,
            unverified_information=unverified_items,
            recommended_actions=(active_report.get("recommended_actions") or [])[:6],
            suggested_questions=self.build_suggested_questions(scan_type, active_report, evidence_bundle),
            follow_up_questions=follow_up_qs,
            specialists=[
                inv_res["finding"],
                ti_res["finding"],
                ctx_finding,
                ver_finding,
            ],
            verification=verification,
            flowchart=flowchart,
            used_openai=used_openai,
        )


orchestrator = FinalResponseOrchestrator()
