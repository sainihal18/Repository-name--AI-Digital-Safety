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
    APK_MALWARE_SCAM = "APK_MALWARE_SCAM"
    REMOTE_ACCESS_TRAP = "REMOTE_ACCESS_TRAP"
    UTILITY_DISCONNECTION_SCAM = "UTILITY_DISCONNECTION_SCAM"
    LOAN_SCAM = "LOAN_SCAM"
    PHISHING_LINK_SMS = "PHISHING_LINK_SMS"
    GENERAL_PROMOTIONAL = "GENERAL_PROMOTIONAL"
    UNKNOWN = "UNKNOWN"


def classify_message_type(text: str) -> SMSClass:
    """Classify an SMS into one of the known message types across EN/HI/TE."""
    text_lower = text.lower()

    from backend.analyzers.multilingual import analyze_multilingual
    from backend.rules.patterns import (
        APK_MALWARE_PATTERNS,
        DIGITAL_ARREST_PATTERNS,
        INVESTMENT_SCAM_PATTERNS,
        JOB_SCAM_PATTERNS,
        LOAN_SCAM_PATTERNS,
        OTP_REGEX,
        REMOTE_ACCESS_AND_DIALER_PATTERNS,
        UPI_SCAM_PATTERNS,
        URL_REGEX,
        UTILITY_AND_TAX_PATTERNS,
    )

    ml_ctx = analyze_multilingual(text)
    cats = set(ml_ctx["matched_categories"])

    if any(p in text_lower for p in DIGITAL_ARREST_PATTERNS) or "digital_arrest" in cats:
        return SMSClass.DIGITAL_ARREST_SCAM

    if any(p in text_lower for p in APK_MALWARE_PATTERNS) or "apk_malware" in cats:
        return SMSClass.APK_MALWARE_SCAM

    if any(p in text_lower for p in REMOTE_ACCESS_AND_DIALER_PATTERNS) or "remote_access_dialer" in cats:
        return SMSClass.REMOTE_ACCESS_TRAP

    if "electricity_disconnection" in cats or any(
        w in text_lower for w in ("electricity bill", "power supply will be cut", "cut off tonight", "bill-update")
    ):
        return SMSClass.UTILITY_DISCONNECTION_SCAM

    if any(p in text_lower for p in INVESTMENT_SCAM_PATTERNS) or "double your money" in text_lower:
        return SMSClass.INVESTMENT_SCAM

    if any(
        p in text_lower
        for p in [
            "you have won", "you won", "lucky draw", "lottery",
            "claim your prize", "won rs", "won \u20b9",
            "लॉटरी", "इनाम", "లాటరీ", "గెలిచారు",
        ]
    ):
        return SMSClass.PRIZE_LOTTERY_SCAM

    if any(p in text_lower for p in JOB_SCAM_PATTERNS) or (
        ("earn" in text_lower or "job" in text_lower or "tasks" in text_lower or "घर बैठे" in text_lower or "ఇంట్లో" in text_lower)
        and any(w in text_lower for w in ["daily", "registration fee", "training fee", "per day", "शुल्क", "ఫీజు"])
    ):
        return SMSClass.JOB_SCAM

    if any(p in text_lower for p in LOAN_SCAM_PATTERNS):
        return SMSClass.LOAN_SCAM

    if (
        ("kyc" in text_lower or "केवाईसी" in text_lower or "కేవైసీ" in text_lower or "kyc_suspension" in cats)
        and any(w in text_lower for w in ["expired", "update", "verify", "suspended", "blocked", "expires", "बंद", "अपडेट", "అప్‌డేట్", "బ్లాక్", "cheyandi", "karein"])
    ) or (
        any(w in text_lower for w in ["account will be blocked", "account suspended", "blocked today", "khata band", "खाता बंद", "ఖాతా బ్లాక్"])
        and (bool(URL_REGEX.search(text_lower)) or "kyc_suspension" in cats)
    ):
        return SMSClass.KYC_SCAM

    if OTP_REGEX.search(text):
        return SMSClass.OTP_AUTHENTICATION

    if re.search(
        r"(debited|credited|deducted|withdrawn|spent|available balance|payment successful)",
        text_lower,
    ):
        return SMSClass.BANK_TRANSACTION

    if any(p in text_lower for p in UPI_SCAM_PATTERNS + UTILITY_AND_TAX_PATTERNS) or "upi_refund_or_collect" in cats or "upi" in text_lower:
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
