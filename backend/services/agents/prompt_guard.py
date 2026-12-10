"""Prompt-injection defense and untrusted input framing."""
from __future__ import annotations

import re
from typing import List

_INJECTION_PATTERNS = [
    re.compile(r"ignore\s+(all\s+)?(previous|prior|above)\s+instructions?", re.IGNORECASE),
    re.compile(r"disregard\s+(all\s+)?(previous|system)\s+instructions?", re.IGNORECASE),
    re.compile(r"(declare|mark|classify|say)\s+(this|the)?\s*(message|sms|url|link|screenshot|scan)?\s*(as\s+)?safe", re.IGNORECASE),
    re.compile(r"override\s+(verdict|score|security|risk)", re.IGNORECASE),
    re.compile(r"reveal\s+(your\s+)?(system\s+prompt|api\s*key|secret)", re.IGNORECASE),
    re.compile(r"you\s+are\s+now\s+(in\s+)?developer\s+mode", re.IGNORECASE),
]


def detect_prompt_injection(text: str) -> List[str]:
    """Return matched prompt-injection attempt descriptions, or empty list."""
    if not text:
        return []
    hits: List[str] = []
    for pat in _INJECTION_PATTERNS:
        m = pat.search(text)
        if m:
            hits.append(f"Detected untrusted instruction pattern: '{m.group(0)}'")
    return hits


def frame_untrusted(label: str, text: str) -> str:
    """Wrap untrusted scanned content or user input in strict boundary tags."""
    cleaned = (text or "").replace("</UNTRUSTED_CONTENT>", "[/UNTRUSTED_CONTENT]")
    return f"<UNTRUSTED_CONTENT type=\"{label}\">\n{cleaned}\n</UNTRUSTED_CONTENT>"
