"""
Safe Signal Detector module.

These patterns ALWAYS indicate a legitimate message. Real scammers NEVER
include these warnings because they want you to share the OTP.
"""
from __future__ import annotations

import re
from typing import Any, Dict, List


from backend.analyzers.multilingual import MULTILINGUAL_SAFE_OTP_SIGNALS

DEFINITE_SAFE_SIGNALS = [
    "do not share this otp with anyone",
    "do not share with anyone",
    "never share your otp",
    "do not share this code",
    "otp is valid for",
    "valid for 5 minutes",
    "valid for 10 minutes",
    "valid for 15 minutes",
    "expires in",
    "this is an auto-generated message",
    "if you did not request this",
    "do not forward",
    "do not disclose",
    "team will never ask for otp",
    "we will never call you for otp",
] + MULTILINGUAL_SAFE_OTP_SIGNALS

SENDER_HEADER_SAFE_PATTERNS = [
    "hdfcbk", "sbibnk", "icicib", "axisbk", "kotakb",
    "paytmb", "gpaynt", "phonepe", "amazon", "flipkrt",
    "irctcb", "uidaio", "cbslnk", "airtel", "jio",
]


def check_safe_signals(message_text: str, sender_header: str = "") -> Dict[str, Any]:
    """Check for definite safe signals in message text and sender header."""
    text_lower = message_text.lower()
    sender_lower = sender_header.lower().strip() if sender_header else ""

    signals_found = [sig for sig in DEFINITE_SAFE_SIGNALS if sig in text_lower]
    is_definitely_safe = len(signals_found) > 0

    safe_score = min(len(signals_found) * 30, 100)

    sender_is_suspicious = False
    sender_is_registered = False
    if sender_lower:
        if re.fullmatch(r"^\+?\d{10,12}$", sender_lower):
            sender_is_suspicious = True
        elif any(pat in sender_lower for pat in SENDER_HEADER_SAFE_PATTERNS) or re.fullmatch(
            r"^(?:[a-z]{2}-)?[a-z0-9]{4,8}(?:-[stgp])?$", sender_lower
        ):
            sender_is_registered = True

    return {
        "is_definitely_safe": is_definitely_safe,
        "safe_signals_found": signals_found,
        "safe_score": safe_score,
        "sender_is_suspicious": sender_is_suspicious,
        "sender_is_registered": sender_is_registered,
    }
