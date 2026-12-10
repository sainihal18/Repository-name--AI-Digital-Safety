"""SMS message type classifier."""
from __future__ import annotations

import re
from enum import Enum


class SMSClass(str, Enum):
    OTP_AUTHENTICATION = "OTP_AUTHENTICATION"
    BANK_TRANSACTION = "BANK_TRANSACTION"
    BANK_ALERT_LEGITIMATE = "BANK_ALERT_LEGITIMATE"
    KYC_SCAM = "KYC_SCAM"
    UPI_PAYMENT = "UPI_PAYMENT"
    DELIVERY_UPDATE = "DELIVERY_UPDATE"
    JOB_SCAM = "JOB_SCAM"
    INVESTMENT_SCAM = "INVESTMENT_SCAM"
    PRIZE_LOTTERY_SCAM = "PRIZE_LOTTERY_SCAM"
    GOVERNMENT_IMPERSONATION = "GOVERNMENT_IMPERSONATION"
    DIGITAL_ARREST_SCAM = "DIGITAL_ARREST_SCAM"
    LOAN_SCAM = "LOAN_SCAM"
    PHISHING_LINK_SMS = "PHISHING_LINK_SMS"
    GENERAL_PROMOTIONAL = "GENERAL_PROMOTIONAL"
    UNKNOWN = "UNKNOWN"


def classify_message_type(text: str) -> SMSClass:
    """Classify an SMS into one of the known message types."""
    text_lower = text.lower()

    from backend.rules.patterns import (
        DIGITAL_ARREST_PATTERNS,
        INVESTMENT_SCAM_PATTERNS,
        JOB_SCAM_PATTERNS,
        LOAN_SCAM_PATTERNS,
        UPI_SCAM_PATTERNS,
        URL_REGEX,
    )

    if any(p in text_lower for p in DIGITAL_ARREST_PATTERNS):
        return SMSClass.DIGITAL_ARREST_SCAM

    if any(p in text_lower for p in INVESTMENT_SCAM_PATTERNS) or "double your money" in text_lower:
        return SMSClass.INVESTMENT_SCAM

    if any(
        p in text_lower
        for p in [
            "you have won", "you won", "lucky draw", "lottery",
            "claim your prize", "won rs", "won \u20b9",
        ]
    ):
        return SMSClass.PRIZE_LOTTERY_SCAM

    if any(p in text_lower for p in JOB_SCAM_PATTERNS) or (
        ("earn" in text_lower or "job" in text_lower or "tasks" in text_lower)
        and any(w in text_lower for w in ["daily", "registration fee", "training fee", "per day"])
    ):
        return SMSClass.JOB_SCAM

    if any(p in text_lower for p in LOAN_SCAM_PATTERNS):
        return SMSClass.LOAN_SCAM

    if (
        "kyc" in text_lower
        and any(w in text_lower for w in ["expired", "update", "verify", "suspended", "blocked", "expires"])
    ) or (
        any(w in text_lower for w in ["account will be blocked", "account suspended", "blocked today"])
        and bool(URL_REGEX.search(text_lower))
    ):
        return SMSClass.KYC_SCAM

    if re.search(r"\b(otp|one[\s-]?time[\s-]?password|verification code|security code)\b", text_lower):
        return SMSClass.OTP_AUTHENTICATION

    if re.search(
        r"(debited|credited|deducted|withdrawn|spent|available balance|payment successful)",
        text_lower,
    ):
        return SMSClass.BANK_TRANSACTION

    if any(p in text_lower for p in UPI_SCAM_PATTERNS) or "upi" in text_lower:
        return SMSClass.UPI_PAYMENT

    if any(p in text_lower for p in ["delivery", "courier", "parcel", "package", "shipped", "reschedule"]):
        return SMSClass.DELIVERY_UPDATE

    if any(p in text_lower for p in ["income tax", "trai", "police", "customs"]):
        return SMSClass.GOVERNMENT_IMPERSONATION

    if URL_REGEX.search(text_lower):
        return SMSClass.PHISHING_LINK_SMS

    if any(w in text_lower for w in ["sale", "discount", "% off", "offer valid", "unsubscribe", "shop now"]):
        return SMSClass.GENERAL_PROMOTIONAL

    if "bank" in text_lower and "alert" in text_lower:
        return SMSClass.BANK_ALERT_LEGITIMATE

    return SMSClass.UNKNOWN
