"""Evidence fusion engine — combines all signals with weighted scoring."""
from __future__ import annotations

from typing import Any, Dict, List

EVIDENCE_WEIGHTS = {
    # Safe signals REDUCE risk
    "safe_signal_do_not_share": -40,
    "safe_signal_expiry_time": -20,
    "safe_signal_auto_generated": -15,
    "sender_is_registered_header": -25,
    # Scam signals INCREASE risk
    "suspicious_url_in_message": +50,
    "sender_is_mobile_number": +45,
    "urgency_account_threat": +35,
    "kyc_pressure": +40,
    "digital_arrest_pattern": +90,
    "prize_lottery_pattern": +60,
    "payment_request_for_delivery": +55,
    # User context signals
    "user_confirmed_initiated": -30,
    "user_denied_initiated": +40,
    "user_not_sure": +10,
    "user_says_link_present": +25,
    "user_says_share_request": +50,
}


def calculate_final_risk(
    ml_model_score: int,
    rule_engine_score: int,
    user_context_answers: Dict[str, str],
    safe_signals: Dict[str, Any],
    sms_class: str,
    threat_intel_score: int = 0,
) -> Dict[str, Any]:
    """Calculate the final calibrated risk score by fusing all evidence."""

    # 1. Base weights
    base_score = ml_model_score * 0.40
    rule_score = rule_engine_score * 0.25
    threat_intel_weighted = threat_intel_score * 0.15

    # 2. Context processing
    user_context_score = 0
    context_evidence: List[str] = []

    for q_id, answer in user_context_answers.items():
        ans_upper = answer.upper()

        if q_id.endswith("q1") and ans_upper == "YES":
            user_context_score += EVIDENCE_WEIGHTS["user_confirmed_initiated"]
            context_evidence.append("user_confirmed_initiated")
        elif q_id.endswith("q1") and ans_upper == "NO":
            user_context_score += EVIDENCE_WEIGHTS["user_denied_initiated"]
            context_evidence.append("user_denied_initiated")
        elif q_id.endswith("q1") and "NOT SURE" in ans_upper:
            user_context_score += EVIDENCE_WEIGHTS["user_not_sure"]
            context_evidence.append("user_not_sure")

        if q_id == "otp_q3" and ans_upper == "YES":
            user_context_score += EVIDENCE_WEIGHTS["user_says_share_request"]
            context_evidence.append("user_says_share_request")

        if q_id in ("otp_q4", "kyc_q2", "bank_q2") and ans_upper == "YES":
            user_context_score += EVIDENCE_WEIGHTS["user_says_link_present"]
            context_evidence.append("user_says_link_present")

        if q_id == "delivery_q2" and ans_upper == "YES":
            user_context_score += EVIDENCE_WEIGHTS["payment_request_for_delivery"]
            context_evidence.append("payment_request_for_delivery")

    context_weighted = user_context_score * 0.20

    # 3. Safe signal adjustments (English + Hindi/Hinglish + Telugu/Tenglish)
    safe_adjustments = 0
    safe_found = str(safe_signals.get("safe_signals_found", [])).lower()

    if any(
        k in safe_found
        for k in (
            "do not share", "never share", "साझा न करें", "शेयर न करें", "न बताएं",
            "షేర్ చేయవద్దు", "చెప్పకండి", "పంచుకోవద్దు", "share na karein", "share cheyyakandi",
        )
    ):
        safe_adjustments += EVIDENCE_WEIGHTS["safe_signal_do_not_share"]
        context_evidence.append("safe_signal_do_not_share")

    if any(
        k in safe_found
        for k in ("valid for", "expires", "मान्य है", "मान्य", "చెల్లుతుంది", "chellutundi", "manya hai")
    ):
        safe_adjustments += EVIDENCE_WEIGHTS["safe_signal_expiry_time"]
        context_evidence.append("safe_signal_expiry_time")

    if safe_signals.get("sender_is_registered") or safe_signals.get("sender_is_registered_header"):
        safe_adjustments += EVIDENCE_WEIGHTS["sender_is_registered_header"]
        context_evidence.append("sender_is_registered_header")

    if safe_signals.get("sender_is_suspicious"):
        safe_adjustments += EVIDENCE_WEIGHTS["sender_is_mobile_number"]
        context_evidence.append("sender_is_mobile_number")

    # 4. Critical overrides based on SMS class
    if sms_class in ("DIGITAL_ARREST_SCAM", "APK_MALWARE_SCAM", "REMOTE_ACCESS_TRAP"):
        safe_adjustments += EVIDENCE_WEIGHTS["digital_arrest_pattern"]
    elif sms_class == "UTILITY_DISCONNECTION_SCAM":
        safe_adjustments += 55
    elif sms_class == "PRIZE_LOTTERY_SCAM":
        if user_context_answers.get("prize_q1", "").upper() == "NO":
            safe_adjustments += EVIDENCE_WEIGHTS["prize_lottery_pattern"]

    # Calculate final score
    final_score_raw = (
        base_score + rule_score + context_weighted
        + threat_intel_weighted + safe_adjustments
    )

    # Cap between 1 and 99
    final_score = max(1, min(99, int(final_score_raw)))

    # Determine verdict (must match Verdict enum values exactly)
    if final_score <= 34:
        verdict = "LOW RISK"
    elif final_score <= 49:
        verdict = "SUSPICIOUS"
    elif final_score <= 74:
        verdict = "HIGH RISK"
    else:
        verdict = "CRITICAL"

    return {
        "final_score": final_score,
        "verdict": verdict,
        "applied_evidence": context_evidence,
    }
