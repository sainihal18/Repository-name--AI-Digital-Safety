"""Entity extractor for SMS, URL, and Screenshot OCR texts."""
from __future__ import annotations

import re
from typing import Any, Dict

_BRAND_PATTERNS = [
    ("SBI", re.compile(r"\b(sbi|state bank of india)\b", re.IGNORECASE)),
    ("HDFC Bank", re.compile(r"\b(hdfc\s*bank|hdfcbk|hdfc)\b", re.IGNORECASE)),
    ("ICICI Bank", re.compile(r"\b(icici\s*bank|icicib|icici)\b", re.IGNORECASE)),
    ("Axis Bank", re.compile(r"\b(axis\s*bank|axisbk|axis)\b", re.IGNORECASE)),
    ("Kotak Bank", re.compile(r"\b(kotak\s*bank|kotakb|kotak)\b", re.IGNORECASE)),
    ("Paytm", re.compile(r"\b(paytm|paytmb)\b", re.IGNORECASE)),
    ("Google Pay", re.compile(r"\b(google\s*pay|gpay)\b", re.IGNORECASE)),
    ("PhonePe", re.compile(r"\bphonepe\b", re.IGNORECASE)),
    ("Amazon", re.compile(r"\b(amazon|amznin)\b", re.IGNORECASE)),
    ("Flipkart", re.compile(r"\b(flipkart|flipkrt)\b", re.IGNORECASE)),
    ("IRCTC", re.compile(r"\birctc\b", re.IGNORECASE)),
    ("BlueDart", re.compile(r"\bblue\s*dart\b", re.IGNORECASE)),
    ("Delhivery", re.compile(r"\bdelhivery\b", re.IGNORECASE)),
    ("FedEx", re.compile(r"\bfedex\b", re.IGNORECASE)),
    ("DHL", re.compile(r"\bdhl\b", re.IGNORECASE)),
    ("India Post", re.compile(r"\bindia\s*post\b", re.IGNORECASE)),
    ("Google", re.compile(r"\bgoogle\b", re.IGNORECASE)),
    ("Microsoft", re.compile(r"\bmicrosoft\b", re.IGNORECASE)),
    ("Apple", re.compile(r"\bapple\b", re.IGNORECASE)),
]


def extract_entities(text: str) -> Dict[str, Any]:
    """Extract structured entities from SMS or OCR text."""
    text_lower = text.lower()

    company_name = ""
    for canonical, pat in _BRAND_PATTERNS:
        if pat.search(text):
            company_name = canonical
            break

    if not company_name:
        try:
            import spacy
            nlp = spacy.load("en_core_web_sm")
            doc = nlp(text)
            for ent in doc.ents:
                if ent.label_ == "ORG" and ent.text.strip().lower() not in ("otp", "kyc", "upi", "pin", "cvv"):
                    company_name = ent.text.strip()
                    break
        except Exception:
            pass

    from backend.rules.patterns import CURRENCY_REGEX, OTP_NUMBER_REGEX, PHONE_REGEX, URL_REGEX

    amount_match = CURRENCY_REGEX.search(text)
    amount = amount_match.group(0) if amount_match else ""
    all_amounts = [m.group(0) for m in CURRENCY_REGEX.finditer(text)]

    otp_code = ""
    if re.search(r"\b(otp|one[\s-]?time[\s-]?password|verification code|security code)\b", text_lower):
        otp_match = OTP_NUMBER_REGEX.search(text)
        if otp_match:
            otp_code = otp_match.group(0)

    phone_numbers = [m.group(0).strip() for m in PHONE_REGEX.finditer(text) if len(re.sub(r"\D", "", m.group(0))) >= 10]
    urls = [m.group(0) for m in URL_REGEX.finditer(text)]

    validity_match = re.search(
        r"(?:valid for|expires in)\s+(\d+\s+(?:minutes?|mins?|hours?|hrs?))",
        text_lower,
    )
    time_validity = validity_match.group(1) if validity_match else ""

    acct_match = re.search(r"(?:account|a/c|card)[^\d]*(\d{4})\b", text_lower)
    account_last_digits = acct_match.group(1) if acct_match else ""

    tracking_match = re.search(r"\b(?:awb|tracking(?:\s*(?:id|no|number))?)[:#\s-]*([A-Z0-9]{6,18})\b", text, re.IGNORECASE)
    tracking_id = tracking_match.group(1) if tracking_match else ""

    txn_match = re.search(r"\b(?:utr|txn|ref(?:erence)?(?:\s*(?:id|no))?)[:#\s-]*([A-Z0-9]{8,24})\b", text, re.IGNORECASE)
    transaction_ref = txn_match.group(1) if txn_match else ""

    return {
        "company_name": company_name,
        "amount": amount,
        "all_amounts": all_amounts,
        "otp_code": otp_code,
        "phone_numbers": phone_numbers,
        "urls": urls,
        "time_validity": time_validity,
        "account_last_digits": account_last_digits,
        "tracking_id": tracking_id,
        "transaction_ref": transaction_ref,
    }
