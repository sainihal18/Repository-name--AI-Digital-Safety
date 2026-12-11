"""Multilingual Detection & Semantic Cue Engine for TRUSTRA AI.

Supports English, Hindi (Devanagari + Hinglish), and Telugu (Telugu script + Tenglish),
plus real-world Indian scam patterns (Digital Arrest, Dropper APK / e-Challan,
Electricity disconnection, Dialer *401# / AnyDesk screen-share, UPI PIN/refund collect,
Income Tax refund, Part-time task jobs) and genuine Hindi/Telugu/English OTP safe signals.
"""
from __future__ import annotations

import re
from typing import Any, Dict, List

_DEVANAGARI_RE = re.compile(r"[\u0900-\u097F]")
_TELUGU_RE = re.compile(r"[\u0C00-\u0C7F]")

# Romanized Hinglish & Tenglish conversational markers
_HINGLISH_MARKERS = {
    "aapka", "aapke", "khata", "bijli", "karo", "karein", "kare", "turant",
    "abhi", "band", "ho", "jayega", "kisi", "mat", "batao", "bataye", "batayein",
    "paise", "paisa", "jeete", "naam", "bhejo", "bheje", "lagao", "sakta", "mein",
    "nahi", "kijiye", "rupaye", "ghar", "baithe", "kamaye", "kamao", "sarkari",
}
_TENGLISH_MARKERS = {
    "mee", "khata", "dabbulu", "cheyandi", "cheyyakandi", "cheppandi", "cheppakandi",
    "ventane", "evaritho", "evariki", "pampandi", "kattandi", "lekapothe", "cut",
    "avutundi", "ayindi", "vachayi", "gelicharu", "intlo", "kurchoni", "panicheyandi",
    "kottandi", "meeru", "ikkada", "nundi", "chepparu", "teesukondi",
}

# Category -> (patterns across EN/HI/TE/Hinglish/Tenglish, English normalized semantic hint)
MULTILINGUAL_SCAM_PATTERNS: Dict[str, Dict[str, Any]] = {
    "digital_arrest": {
        "terms": [
            "digital arrest", "cbi officer", "ed officer", "enforcement directorate",
            "narcotics case", "money laundering", "customs department", "stay on video call",
            "stay on call", "warrant issued", "trai notice", "your number used in crime",
            "cyber crime branch", "police inquiry", "mumbai crime branch",
            # Hindi
            "डिजिटल अरेस्ट", "सीबीआई", "प्रवर्तन निदेशालय", "मनी लॉन्ड्रिंग",
            "नारकोटिक्स", "गिरफ्तार", "गिरफ्तारी वारंट", "वीडियो कॉल पर रहें",
            "किसी को न बताएं", "आपका नंबर अपराध में", "कस्टम्स",
            # Telugu
            "డిజిటల్ అరెస్ట్", "సిబిఐ", "అరెస్ట్ వారెంట్", "మనీ లాండరింగ్",
            "నార్కోటిక్స్", "వీడియో కాల్", "పోలీసు కేసు", "కస్టమ్స్", "ఎవరికీ చెప్పకండి",
            # Hinglish / Tenglish
            "digital arrest", "arrest chestamu", "police case ayindi", "video call lo undandi",
            "aapke naam par parcel", "giraftar", "cbi case",
        ],
        "gloss": "urgent digital arrest threat impersonation cbi police warrant legal action",
    },
    "apk_malware": {
        "terms": [
            ".apk", "rto challan.apk", "mparivahan.apk", "gas bill update.apk",
            "install this app", "download app from link", "download apk",
            "update via apk", "challan app", "vahan parivahan apk",
            # Hindi
            "चालान ऐप", "ऐप डाउनलोड करें", "एपीके", "डाउनलोड करके इंस्टॉल",
            # Telugu
            "చలాన్ యాప్", "యాప్ డౌన్‌లోడ్", "ఇన్‌స్టాల్ చేయండి", "ఎపికె",
            # Hinglish / Tenglish
            "apk download karein", "app install cheyandi", "challan apk",
        ],
        "gloss": "malicious apk download install app e-challan parivahan dropper",
    },
    "electricity_disconnection": {
        "terms": [
            "power supply will be cut", "cut off tonight",
            "electricity will be disconnected", "bill-update", "electricity officer",
            "previous month bill not updated", "power disconnected tonight",
            # Hindi
            "बिजली कनेक्शन कट", "आज रात बिजली",
            "बिजली काट दी जाएगी", "विद्युत विभाग",
            # Telugu
            "కరెంట్ కట్", "ఈ రాత్రి కరెంట్",
            "విద్యుత్ కనెక్షన్ కట్", "పవర్ కట్",
            # Hinglish / Tenglish
            "bijli connection cut", "aaj raat light cut",
            "ee rathri current cut", "power cut avutundi",
        ],
        "gloss": "urgent electricity bill disconnection tonight call officer verify immediately",
    },
    "remote_access_dialer": {
        "terms": [
            "*401#", "**21*", "*21*", "*#21#", "anydesk", "teamviewer",
            "quicksupport", "rustdesk", "screen share", "share your screen",
            "call forwarding code", "dial *401",
            # Hindi
            "स्क्रीन शेयर", "एनीडेस्क", "टीमव्यूअर", "कॉल फॉरवर्ड", "*401# डायल",
            # Telugu
            "స్క్రీన్ షేర్", "ఎనీడెస్క్", "కాల్ ఫార్వర్డ్", "*401# డయల్",
            # Hinglish / Tenglish
            "screen share karein", "anydesk download", "401 dial cheyandi",
        ],
        "gloss": "dialer call forwarding *401# remote access anydesk screen share trap",
    },
    "upi_refund_or_collect": {
        "terms": [
            "collect request", "upi collect", "enter upi pin to receive",
            "enter pin to receive money", "scan to receive money", "accept collect",
            "income tax refund", "tax refund", "it refund", "gpay refund",
            "phonepe refund", "cashback pin",
            # Hindi
            "रिफंड के लिए पिन", "पैसे पाने के लिए पिन", "यूपीआई पिन डालें",
            "इनकम टैक्स रिफंड", "टैक्स रिफंड", "पैसे प्राप्त करने के लिए",
            "क्यूआर स्कैन करें", "ओटीपी बताएं", "पिन नंबर बताएं",
            # Telugu
            "డబ్బులు రావడానికి పిన్", "రీఫండ్ కోసం పిన్", "యూపీఐ పిన్ ఎంటర్",
            "ఆదాయపు పన్ను రీఫండ్", "టాక్స్ రీఫండ్", "క్యూఆర్ స్కాన్ చేయండి",
            "ఓటీపీ చెప్పండి", "పిన్ చెప్పండి",
            # Hinglish / Tenglish
            "paise pane ke liye pin", "pin enter karein", "otp bataye", "otp batayein",
            "dabbulu ravadaniki pin", "pin kottandi", "otp cheppandi", "refund claim",
        ],
        "gloss": "upi pin collect request income tax refund enter pin to receive money otp request",
    },
    "kyc_suspension": {
        "terms": [
            "kyc expired", "kyc suspended", "account will be blocked",
            "update kyc immediately", "pan kyc", "aadhaar kyc",
            # Hindi
            "केवाईसी अपडेट", "केवाईसी समाप्त", "खाता बंद हो जाएगा", "बैंक खाता ब्लॉक",
            "तुरंत अपडेट करें", "पैन कार्ड अपडेट",
            # Telugu
            "కేవైసీ అప్‌డేట్", "మీ ఖాతా బ్లాక్", "బ్యాంక్ ఖాతా నిలిపివేయబడుతుంది",
            "తక్షణమే అప్‌డేట్ చేయండి", "పాన్ కార్డ్ అప్‌డేట్",
            # Hinglish / Tenglish
            "khata band ho jayega", "account block ho jayega", "kyc update karein",
            "mee account block avutundi", "kyc cheyandi", "khata block",
        ],
        "gloss": "urgent kyc expired bank account blocked verify immediately",
    },
    "prize_job_investment": {
        "terms": [
            "registration fee", "processing fee", "double your money",
            "guaranteed returns", "work from home earn", "telegram task",
            # Hindi
            "लॉटरी जीते", "इनाम जीता", "रजिस्ट्रेशन शुल्क", "प्रोसेसिंग फीस",
            "घर बैठे कमाएं", "पैसा दोगुना", "गारंटीड रिटर्न",
            # Telugu
            "లాటరీ గెలిచారు", "బహుమతి గెలిచారు", "రిజిస్ట్రేషన్ ఫీజు",
            "ఇంట్లో కూర్చొని సంపాదించండి", "డబ్బులు రెట్టింపు", "గ్యారంటీ రిటర్న్",
            # Hinglish / Tenglish
            "lottery jeete", "ghar baithe kamaye", "paisa double",
            "intlo kurchoni", "dabbulu double", "registration fee kattandi",
        ],
        "gloss": "prize lottery won reward registration processing fee guaranteed returns job scam",
    },
}

# Legitimate OTP / Transaction safe warnings in English, Hindi, Hinglish, Telugu, Tenglish
MULTILINGUAL_SAFE_OTP_SIGNALS = [
    # Hindi Devanagari
    "किसी के साथ साझा न करें",
    "किसी के साथ शेयर न करें",
    "ओटीपी किसी को न बताएं",
    "ओटीपी साझा न करें",
    "अपना ओटीपी किसी को न दें",
    "मिनट के लिए मान्य है",
    "मिनट तक मान्य",
    "यदि आपने इसका अनुरोध नहीं किया",
    "यह एक स्वचालित संदेश है",
    "बैंक कभी भी ओटीपी नहीं मांगता",
    # Telugu Script
    "ఎవరితోనూ షేర్ చేయవద్దు",
    "ఎవరితోనూ పంచుకోవద్దు",
    "ఓటీపీ ఎవరికీ చెప్పకండి",
    "మీ ఓటీపీని ఎవరితోనూ షేర్ చేయకండి",
    "నిమిషాల వరకు చెల్లుతుంది",
    "నిమిషాలు చెల్లుబాటు అవుతుంది",
    "మీరు దీనిని అభ్యర్థించకపోతే",
    "బ్యాంకు ఎప్పుడూ ఓటీపీ అడగదు",
    # Hinglish & Tenglish
    "otp kisi ke saath share na karein",
    "otp kisi ko na bataye",
    "otp kisi ko na batayein",
    "otp evaritho share cheyyakandi",
    "otp evariki cheppakandi",
    "nimishala varaku chellutundi",
    "minutes ke liye manya hai",
]


def detect_language_and_script(text: str) -> Dict[str, Any]:
    """Identify script/language mix across English, Hindi/Hinglish, and Telugu/Tenglish."""
    dev_count = len(_DEVANAGARI_RE.findall(text))
    tel_count = len(_TELUGU_RE.findall(text))
    ascii_words = set(re.findall(r"[a-z]+", text.lower()))

    hinglish_hits = sorted(ascii_words & _HINGLISH_MARKERS)
    tenglish_hits = sorted(ascii_words & _TENGLISH_MARKERS)

    scripts: List[str] = []
    if dev_count > 0:
        scripts.append("Devanagari (Hindi)")
    if tel_count > 0:
        scripts.append("Telugu")
    if ascii_words:
        scripts.append("Latin")

    if dev_count >= 4 and tel_count >= 4:
        lang = "Multilingual (Hindi + Telugu)"
    elif dev_count >= 4:
        lang = "Hindi (Devanagari)" if not ascii_words else "Hindi + English"
    elif tel_count >= 4:
        lang = "Telugu" if not ascii_words else "Telugu + English"
    elif len(hinglish_hits) >= 2 and len(tenglish_hits) >= 2:
        lang = "Mixed (Hinglish + Tenglish)"
    elif len(hinglish_hits) >= 2:
        lang = "Hinglish (Hindi + English)"
    elif len(tenglish_hits) >= 2:
        lang = "Tenglish (Telugu + English)"
    else:
        lang = "English"

    return {
        "detected_language": lang,
        "detected_scripts": scripts,
        "romanized_markers": hinglish_hits + tenglish_hits,
    }


def analyze_multilingual(text: str) -> Dict[str, Any]:
    """Detect language/script and extract multilingual threat + safe-OTP cues."""
    lower = (text or "").lower()
    lang_info = detect_language_and_script(text or "")

    matched_categories: List[str] = []
    matched_cues: List[str] = []
    glosses: List[str] = []

    for cat, cfg in MULTILINGUAL_SCAM_PATTERNS.items():
        hits = [term for term in cfg["terms"] if term in lower]
        if hits:
            matched_categories.append(cat)
            matched_cues.extend(hits)
            glosses.append(cfg["gloss"])

    safe_hits = [sig for sig in MULTILINGUAL_SAFE_OTP_SIGNALS if sig in lower]

    return {
        **lang_info,
        "matched_categories": matched_categories,
        "matched_cues": list(dict.fromkeys(matched_cues)),
        "multilingual_safe_signals": safe_hits,
        "normalized_english_hints": " ".join(glosses),
    }
