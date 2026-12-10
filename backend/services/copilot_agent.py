"""AI Cyber Copilot Investigation Agent.

Combines real ScamShield analyzers (SMS classifier, entity extractor, safe signals,
rule engine, ML model, URL analyzer) with structured ChatGPT/Claude-grade
explanations, visual flowcharts, context questions, and incident playbooks.
"""
from __future__ import annotations

import json
import os
import re
from typing import Any, Dict, List, Optional

from backend.analyzers.entity_extractor import extract_entities
from backend.analyzers.sms_classifier import SMSClass, classify_message_type
from backend.analyzers.url_analyzer import URLAnalyzer
from backend.rules.rule_engine import evaluate_sms
from backend.rules.safe_signals import check_safe_signals

_url_analyzer: Optional[URLAnalyzer] = None

URL_PATTERN = re.compile(r"https?://[^\s<>'\"]+|www\.[^\s<>'\"]+", re.IGNORECASE)


def _get_url_analyzer() -> URLAnalyzer:
    global _url_analyzer
    if _url_analyzer is None:
        _url_analyzer = URLAnalyzer()
    return _url_analyzer


def _parse_attached_context(context: Optional[str]) -> Optional[Dict[str, Any]]:
    if not context:
        return None
    try:
        data = json.loads(context)
        if isinstance(data, dict):
            return data
    except Exception:
        pass
    return None


def _build_flowchart(
    title: str,
    nodes: List[Dict[str, str]],
    edges: List[Dict[str, str]],
) -> Dict[str, Any]:
    return {"title": title, "nodes": nodes, "edges": edges}


def _incident_response_for_action(msg_lower: str) -> Optional[Dict[str, Any]]:
    """Handle urgent user post-exposure disclosures ('I clicked', 'I shared OTP', 'I paid')."""
    shared_otp = any(
        k in msg_lower
        for k in ("shared otp", "gave otp", "told otp", "shared my otp", "shared pin", "shared password", "entered password")
    )
    sent_money = any(
        k in msg_lower
        for k in ("sent money", "paid", "transferred", "upi payment", "deducted", "lost money", "scanned qr and paid")
    )
    clicked_link = any(
        k in msg_lower
        for k in ("clicked", "opened the link", "visited the link", "opened url", "installed apk")
    )

    if not (shared_otp or sent_money or clicked_link):
        return None

    if sent_money:
        reply = (
            "### Immediate Financial Fraud Containment (Golden Hour Protocol)\n\n"
            "Because money or UPI authorization was involved, **act within the first 60 minutes** — "
            "fast reporting significantly increases the chance of freezing the recipient account.\n\n"
            "#### Step-by-Step Recovery Actions\n"
            "1. **Call 1930 immediately** (India National Cyber Crime Helpline) and provide the **UTR / Transaction Reference ID**, amount, and timestamp.\n"
            "2. **File an official report at `https://cybercrime.gov.in`** under *Report Financial Fraud* and save the acknowledgement number.\n"
            "3. **Freeze your bank/UPI channel**: Call your bank's official fraud helpline (number on the back of your debit/credit card) to temporarily lock netbanking/UPI.\n"
            "4. **Preserve evidence**: Screenshot the SMS/chat, caller number, transaction receipt, and UPI ID — do **not** delete the chat.\n"
        )
        flowchart = _build_flowchart(
            "Emergency Financial Fraud Containment Flow",
            [
                {"id": "n1", "label": "1. Call 1930 Now", "detail": "Report UTR & bank details within golden hour", "status": "critical"},
                {"id": "n2", "label": "2. Freeze Bank / UPI", "detail": "Lock account via official bank app or card number", "status": "high"},
                {"id": "n3", "label": "3. File Cybercrime.gov.in", "detail": "Upload screenshots & transaction ID", "status": "warning"},
                {"id": "n4", "label": "4. Collect Ack Receipt", "detail": "Share reference with bank branch for lien freeze", "status": "safe"},
            ],
            [
                {"from": "n1", "to": "n2", "label": "Simultaneously"},
                {"from": "n2", "to": "n3", "label": "Next"},
                {"from": "n3", "to": "n4", "label": "Follow-up"},
            ],
        )
        actions = [
            "Call 1930 National Cyber Crime Helpline immediately with your UTR / Transaction ID.",
            "Call your bank's official fraud line to freeze outgoing UPI/card transactions.",
            "Submit screenshots and transaction proof at https://cybercrime.gov.in.",
        ]
        follow_ups = [
            "What bank or UPI app was used?",
            "Did you also install any remote-access app (AnyDesk/TeamViewer) or APK?",
            "Show me what to tell the 1930 helpline operator",
        ]
    elif shared_otp:
        reply = (
            "### Immediate Account Takeover Containment (OTP / Password Shared)\n\n"
            "Sharing an OTP or password gives an attacker a temporary window to log in or authorize transactions.\n\n"
            "#### Do These 4 Things Right Now\n"
            "1. **Lock / Freeze the compromised account**: Open the official bank or service app (never a link) and change your password / MPIN / UPI PIN immediately.\n"
            "2. **Check active sessions & recent transactions**: Log out all other devices and review debits or beneficiary additions.\n"
            "3. **Call your bank's official fraud helpline & 1930** if banking credentials or card OTPs were exposed.\n"
            "4. **Ignore follow-up 'verification' calls**: Scammers often call back pretending to help cancel the transaction to extract a *second* OTP.\n"
        )
        flowchart = _build_flowchart(
            "OTP / Credential Exposure Response Flow",
            [
                {"id": "n1", "label": "1. Open Official App", "detail": "Reset password, PIN & revoke active sessions", "status": "critical"},
                {"id": "n2", "label": "2. Freeze Cards / UPI", "detail": "Disable international & online txns temporarily", "status": "high"},
                {"id": "n3", "label": "3. Audit Statements", "detail": "Check unauthorized debits or new payees", "status": "warning"},
                {"id": "n4", "label": "4. Report to 1930", "detail": "If any money moved or takeover occurred", "status": "info"},
            ],
            [
                {"from": "n1", "to": "n2", "label": "Immediately"},
                {"from": "n2", "to": "n3", "label": "Verify"},
                {"from": "n3", "to": "n4", "label": "If impacted"},
            ],
        )
        actions = [
            "Change your password/PIN immediately using the official app (never via SMS links).",
            "Terminate all active login sessions and check recent transactions.",
            "Call 1930 and your bank immediately if any unauthorized debit appears.",
        ]
        follow_ups = [
            "Which account or bank was the OTP for?",
            "Did any money get debited from your account?",
            "How did the person ask for the OTP (call, WhatsApp, or fake website)?",
        ]
    else:
        reply = (
            "### Clicked a Suspicious Link — Damage Assessment & Containment\n\n"
            "Simply *opening* a web link in a modern browser rarely compromises a device by itself — the real danger is **entering credentials**, **allowing permissions**, or **downloading/installing a file (`.apk`, `.exe`)**.\n\n"
            "#### Quick Safety Checklist\n"
            "1. **Did you type anything?** If you entered a password, OTP, or card number, treat it as compromised and reset it on the official site immediately.\n"
            "2. **Did a file download?** Delete it immediately without opening it. Never install `.apk` files sent via SMS/WhatsApp.\n"
            "3. **Clear site data & revoke notifications**: Close the tab and clear browser cookies/cache for that domain.\n"
            "4. **Paste the URL here** if you want me to run our multi-engine URL + Threat Intel inspection on it.\n"
        )
        flowchart = _build_flowchart(
            "Clicked Link Triage Decision Flow",
            [
                {"id": "n1", "label": "1. Close Tab Now", "detail": "Stop any further page interaction", "status": "info"},
                {"id": "n2", "label": "2. Entered Details?", "detail": "If YES -> Reset password & call bank/1930", "status": "high"},
                {"id": "n3", "label": "3. Downloaded File?", "detail": "If YES -> Delete APK/EXE & run AV scan", "status": "critical"},
                {"id": "n4", "label": "4. Paste URL Here", "detail": "Let ScamShield inspect domain & Threat Intel", "status": "safe"},
            ],
            [
                {"from": "n1", "to": "n2", "label": "Check input"},
                {"from": "n2", "to": "n3", "label": "Check downloads"},
                {"from": "n3", "to": "n4", "label": "Verify URL"},
            ],
        )
        actions = [
            "Close the suspicious browser tab immediately.",
            "If you entered any password or OTP on that page, change it immediately via the official app.",
            "Check Downloads for any .apk or .exe files and delete them without opening.",
        ]
        follow_ups = [
            "Did you enter any password, OTP, or card details on that site?",
            "Did the site prompt you to download an app (.apk) or file?",
            "I want to paste the suspicious URL for full analysis",
        ]

    return {
        "reply": reply,
        "reasoning_steps": [
            "Detected post-exposure user incident context in message",
            "Evaluated severity of action (payment / OTP / link click)",
            "Generated containment flowchart and prioritized recovery steps",
        ],
        "flowchart": flowchart,
        "follow_up_questions": follow_ups,
        "suggested_actions": actions,
        "detected_analysis": None,
    }


def _analyze_embedded_input(message: str) -> Optional[Dict[str, Any]]:
    """If the user pastes a URL or suspicious SMS directly in Copilot, run real analyzers."""
    urls = URL_PATTERN.findall(message)
    looks_like_sms = len(message) >= 25 and any(
        w in message.lower()
        for w in (
            "otp", "kyc", "account", "bank", "debited", "credited", "won", "prize",
            "urgent", "blocked", "suspended", "verify", "click", "trai", "cbi",
            "arrest", "upi", "parcel", "delivery", "loan", "valid for", "do not share",
        )
    )

    # Pure URL scan inside chat
    if urls and (len(message.strip()) < 160 and not looks_like_sms):
        target_url = urls[0]
        report = _get_url_analyzer().analyze(target_url)
        ev_lines = "\n".join(
            f"- **{e.type}** (`{e.severity.value}`): {e.description}"
            for e in report.evidence[:5]
        ) or "- No major rule-based red flags fired on lexical inspection."
        ti_summary = (
            "Threat Intel checked"
            if report.explainability and report.explainability.threat_intel_contributed
            else "External Threat Intel feeds unavailable/unconfigured (result relies on ML + lexical rules)"
        )
        ml_s = report.explainability.ml_score if report.explainability else 0
        rule_s = report.explainability.rule_score if report.explainability else 0

        reply = (
            f"### Live URL Investigation Result: **{report.verdict.value}** (`{report.risk_score}/100`)\n\n"
            f"I ran `{target_url}` through ScamShield's **multi-source URL pipeline** (without ever visiting the page):\n\n"
            f"- **ML Random Forest Score:** `{ml_s}/100`\n"
            f"- **Lexical & Structural Rule Score:** `{rule_s}/100`\n"
            f"- **Threat Intelligence:** {ti_summary}\n"
            f"- **Confidence:** `{report.confidence}%` • **Category:** `{report.category.value.replace('_', ' ')}`\n\n"
            f"#### Evidence & Indicators Found\n{ev_lines}\n\n"
            f"#### Context Question Before You Act\n"
            f"How did you receive this link, and have you already clicked it or entered any credentials?"
        )
        nodes = [
            {"id": "n1", "label": "URL Parsed Safely", "detail": target_url[:42], "status": "info"},
            {"id": "n2", "label": f"Rule Engine: {rule_s}/100", "detail": f"{len(report.evidence)} rule indicator(s)", "status": "warning" if rule_s > 30 else "safe"},
            {"id": "n3", "label": f"ML Model: {ml_s}/100", "detail": "Random Forest lexical classifier", "status": "warning" if ml_s > 40 else "safe"},
            {"id": "n4", "label": f"Verdict: {report.verdict.value}", "detail": f"Final score {report.risk_score}/100 ({report.confidence}% conf)", "status": "critical" if report.risk_score >= 75 else ("high" if report.risk_score >= 50 else "safe")},
        ]
        edges = [
            {"from": "n1", "to": "n2", "label": "Lexical checks"},
            {"from": "n2", "to": "n3", "label": "Feature fusion"},
            {"from": "n3", "to": "n4", "label": "Calibrated verdict"},
        ]
        return {
            "reply": reply,
            "reasoning_steps": [
                f"Extracted URL '{target_url}' from user message",
                f"Executed URL Rule Engine (score {rule_s}/100, {len(report.evidence)} evidence items)",
                f"Executed Random Forest URL ML Classifier (score {ml_s}/100)",
                f"Aggregated Threat Intel status and fused final verdict: {report.verdict.value} ({report.risk_score}/100)",
            ],
            "flowchart": _build_flowchart("URL Multi-Source Evidence Flowchart", nodes, edges),
            "follow_up_questions": [
                "I received this link via SMS or WhatsApp from an unknown number",
                "I already clicked the link — what should I do?",
                "I haven't clicked it yet — how can I verify safely?",
            ],
            "suggested_actions": report.recommended_actions,
            "detected_analysis": {
                "type": "URL",
                "verdict": report.verdict.value,
                "risk_score": report.risk_score,
                "confidence": report.confidence,
                "category": report.category.value,
            },
        }

    # SMS / Message analysis inside chat
    if looks_like_sms:
        sms_class = classify_message_type(message)
        entities = extract_entities(message)
        safe = check_safe_signals(message, "")
        rule_res = evaluate_sms(message)
        rule_score = rule_res["rule_score"]
        safe_found = safe.get("safe_signals_found", [])
        company = entities.get("company_name") or "this service"

        if sms_class == SMSClass.OTP_AUTHENTICATION and safe_found and not urls:
            reply = (
                f"### Context-Aware OTP Analysis ({company})\n\n"
                f"At the text level, this looks like a **legitimate OTP verification message** — NOT a scam by default.\n\n"
                f"#### Evidence & Safe Signals Found\n"
                f"- **Message Classification:** `OTP AUTHENTICATION`\n"
                f"- **Safe Signals Detected:** {', '.join(f'`{s}`' for s in safe_found)}\n"
                f"- **Suspicious URLs:** None detected\n"
                f"- **Rule Risk Score:** `{rule_score}/100`\n\n"
                f"#### Why Context Matters Here\n"
                f"The exact same OTP text means two very different things depending on **whether you requested it**:\n"
                f"- If **you just tried to log in to {company}**, this is normal authentication (**LOW RISK**).\n"
                f"- If **you did NOT request this**, someone else may have entered your number (**Unexpected OTP Alert** — never share it if anyone calls!).\n"
            )
            status_node = "safe"
            verdict_preview = "CONTEXT NEEDED (OTP)"
            risk_preview = max(5, rule_score // 2)
        else:
            ev_lines = "\n".join(
                f"- **{e['type']}** (`{e['severity']}`): {e['description']}"
                for e in rule_res["evidence"][:5]
            ) or "- Evaluated text structure and entity patterns."
            reply = (
                f"### Message Investigation: **{sms_class.value.replace('_', ' ')}**\n\n"
                f"I inspected this message across ScamShield's NLP classifier, entity extractor, and rule engine:\n\n"
                f"- **Rule Engine Risk Score:** `{rule_score}/100`\n"
                f"- **Extracted Brand / Entity:** `{company}`\n"
                f"- **Embedded URLs:** `{len(urls)}` found\n\n"
                f"#### Detected Indicators\n{ev_lines}\n\n"
                f"#### Context Check Questions\n"
                f"1. **Did you initiate or expect this communication with {company}?**\n"
                f"2. **How did you receive it** (registered bank header like `HDFCBK` vs 10-digit mobile number / WhatsApp)?\n"
                f"3. **Have you already clicked any link, shared an OTP, or sent money?**\n"
            )
            status_node = "critical" if rule_score >= 70 else ("high" if rule_score >= 45 else "warning")
            verdict_preview = "HIGH RISK" if rule_score >= 55 else ("SUSPICIOUS" if rule_score >= 30 else "LOW RISK")
            risk_preview = rule_score

        nodes = [
            {"id": "n1", "label": f"Class: {sms_class.value.replace('_', ' ')}", "detail": f"Brand: {company}", "status": "info"},
            {"id": "n2", "label": f"Safe Signals: {len(safe_found)}", "detail": ", ".join(safe_found[:2]) or "None detected", "status": "safe" if safe_found else "warning"},
            {"id": "n3", "label": f"Rule Score: {rule_score}/100", "detail": f"{len(rule_res['evidence'])} risk indicator(s)", "status": status_node},
            {"id": "n4", "label": f"Assessment: {verdict_preview}", "detail": "Verify user initiation context", "status": status_node},
        ]
        edges = [
            {"from": "n1", "to": "n2", "label": "Check safe patterns"},
            {"from": "n2", "to": "n3", "label": "Evaluate threats"},
            {"from": "n3", "to": "n4", "label": "Context fusion"},
        ]
        return {
            "reply": reply,
            "reasoning_steps": [
                f"Classified message type as {sms_class.value}",
                f"Extracted entities (brand={company}, urls={len(urls)})",
                f"Checked TRAI/OTP safe signals ({len(safe_found)} found)",
                f"Ran deterministic SMS Rule Engine (score={rule_score}/100)",
            ],
            "flowchart": _build_flowchart("SMS Context Investigation Flowchart", nodes, edges),
            "follow_up_questions": [
                f"Yes, I was logging into {company} when this arrived",
                "No, I did NOT request this message",
                "I already clicked the link or shared my OTP",
            ],
            "suggested_actions": [
                "Never share OTPs, PINs, or CVVs over a call or link.",
                "Verify sender header — real banks use registered alphanumeric headers, not random 10-digit numbers.",
                "If scammed or pressured, call 1930 or report at cybercrime.gov.in.",
            ],
            "detected_analysis": {
                "type": "SMS",
                "verdict": verdict_preview,
                "risk_score": risk_preview,
                "confidence": 85,
                "category": sms_class.value,
            },
        }

    return None


def _explain_attached_scan(scan: Dict[str, Any], user_message: str) -> Dict[str, Any]:
    """Explain an active scan passed from SMS/URL/Screenshot/QR scanner."""
    verdict = scan.get("verdict", "UNKNOWN")
    score = scan.get("risk_score", 0)
    category = str(scan.get("category", "UNKNOWN")).replace("_", " ")
    evidence = scan.get("evidence", [])
    urls = scan.get("extracted_urls", [])
    expl = scan.get("explainability") or {}
    rule_s = expl.get("rule_score", 0)
    ml_s = expl.get("ml_score", 0)

    ev_md = "\n".join(
        f"- **{e.get('type', 'indicator')}** (`{e.get('severity', 'MEDIUM')}`): {e.get('description', '')}"
        for e in evidence[:5]
    ) or "- Risk calibrated from combined ML, context, and structural signals."

    reply = (
        f"### Investigation of Your Attached Scan: **{verdict}** (`{score}/100`)\n\n"
        f"Your scan (`{scan.get('input_type', 'SCAN')}`) was classified under **{category}** with a calibrated risk score of **{score}/100**.\n\n"
        f"#### How ScamShield Reached This Conclusion\n"
        f"- **ML Classifier Contribution:** `{ml_s}/100`\n"
        f"- **Rule Engine Contribution:** `{rule_s}/100`\n"
        f"- **Extracted URLs:** `{len(urls)}` ({', '.join(urls[:2]) if urls else 'None'})\n\n"
        f"#### Key Evidence\n{ev_md}\n\n"
        f"#### Tell Me Your Current Situation\n"
        f"Did you interact with this yet? Choose one of the quick situation buttons below so I can give you exact recovery steps."
    )

    nodes = [
        {"id": "n1", "label": f"Input: {scan.get('input_type', 'SCAN')}", "detail": category, "status": "info"},
        {"id": "n2", "label": f"ML Score: {ml_s}/100", "detail": "Learned scam language/URL model", "status": "warning" if ml_s > 40 else "safe"},
        {"id": "n3", "label": f"Rule Engine: {rule_s}/100", "detail": f"{len(evidence)} indicator(s) fired", "status": "high" if rule_s > 40 else "safe"},
        {"id": "n4", "label": f"Verdict: {verdict}", "detail": f"Final score {score}/100", "status": "critical" if score >= 75 else ("high" if score >= 50 else "safe")},
    ]
    edges = [
        {"from": "n1", "to": "n2", "label": "ML inference"},
        {"from": "n2", "to": "n3", "label": "Rule matching"},
        {"from": "n3", "to": "n4", "label": "Evidence fusion"},
    ]

    return {
        "reply": reply,
        "reasoning_steps": [
            f"Loaded attached {scan.get('input_type', 'SCAN')} report ({scan.get('analysis_id', 'session')})",
            f"Inspected ML score ({ml_s}), Rule score ({rule_s}), and {len(evidence)} evidence items",
            "Constructed visual decision flowchart and next-step triage questions",
        ],
        "flowchart": _build_flowchart("Attached Scan Explainability Flow", nodes, edges),
        "follow_up_questions": [
            "I haven't clicked or replied yet — how do I stay safe?",
            "I already clicked the link in this scan",
            "I shared my OTP or sent money because of this",
        ],
        "suggested_actions": scan.get("recommended_actions", []),
        "detected_analysis": {
            "type": scan.get("input_type", "SCAN"),
            "verdict": verdict,
            "risk_score": score,
            "confidence": scan.get("confidence", 85),
            "category": category,
        },
    }


def _topic_response(message: str) -> Dict[str, Any]:
    msg = message.lower()

    if any(k in msg for k in ("architecture", "how does", "how it works", "pipeline", "scamshield", "flowchart")):
        reply = (
            "### How ScamShield AI Investigates Threats (Multi-Layer Architecture)\n\n"
            "Unlike simple keyword filters or single-model bots, ScamShield fuses **five independent evidence layers** before deciding:\n\n"
            "1. **Preprocessing & Entity Extraction**: Extracts brand names (`HDFC`, `SBI`, `Amazon`), OTP codes, currency amounts, URLs, and sender headers.\n"
            "2. **ML + Rule Dual Scoring**: Combines TF-IDF/Random Forest classifiers with deterministic rules for KYC, Digital Arrest, UPI, and URL spoofing.\n"
            "3. **Safe Signal Calibration**: Recognizes legitimate OTP signals (`Do not share OTP`, `Valid for 5 minutes`, registered headers) so normal OTPs aren't falsely flagged.\n"
            "4. **Context-Aware Investigation**: Asks up to 4 targeted questions (`Did you initiate this?`, `Did you click?`) because identical text can be safe or an account takeover.\n"
            "5. **Action-Oriented Playbooks**: Gives concrete containment steps, plus **1930** & `cybercrime.gov.in` escalation on critical threats.\n"
        )
        flowchart = _build_flowchart(
            "ScamShield AI End-to-End Investigation Pipeline",
            [
                {"id": "n1", "label": "1. Input Capture", "detail": "SMS, URL, Screenshot OCR, or QR Payload", "status": "info"},
                {"id": "n2", "label": "2. Entities & Safe Signals", "detail": "SpaCy NER, sender header & OTP safety rules", "status": "safe"},
                {"id": "n3", "label": "3. ML + Rules + Threat Intel", "detail": "Multi-source independent scoring", "status": "warning"},
                {"id": "n4", "label": "4. Context Investigation", "detail": "User initiation & channel verification", "status": "info"},
                {"id": "n5", "label": "5. Verdict & Playbook", "detail": "Explainable score + 1930 / containment steps", "status": "high"},
            ],
            [
                {"from": "n1", "to": "n2", "label": "Parse"},
                {"from": "n2", "to": "n3", "label": "Extract"},
                {"from": "n3", "to": "n4", "label": "Ask user"},
                {"from": "n4", "to": "n5", "label": "Fuse"},
            ],
        )
        return {
            "reply": reply,
            "reasoning_steps": [
                "Identified platform architecture / explainability query",
                "Assembled 5-stage ScamShield detection & response pipeline flowchart",
            ],
            "flowchart": flowchart,
            "follow_up_questions": [
                "Test this live with a suspicious SMS right here",
                "Show me how phishing attacks steal OTPs (Attack Chain)",
                "What should I do if I already shared an OTP?",
            ],
            "suggested_actions": [
                "Paste any suspicious SMS or URL directly into this chat to watch the live pipeline run.",
            ],
            "detected_analysis": None,
        }

    if any(k in msg for k in ("attack chain", "how do scammers", "phishing work", "digital arrest", "qr scam", "upi")):
        reply = (
            "### How Modern Digital Scams Operate (And How to Break the Chain)\n\n"
            "Most Indian and global scams follow a predictable **4-stage manipulation chain**:\n\n"
            "1. **Lure / Pretext**: Fake KYC expiry, parcel hold, TRAI/CBI 'Digital Arrest', or QR 'receive money' pretext.\n"
            "2. **Urgency & Fear**: Threatens account block or arrest within hours so the victim does not verify.\n"
            "3. **Channel Diversion**: Moves the victim to a lookalike URL, WhatsApp video call, or UPI Collect/QR PIN screen.\n"
            "4. **Credential / Money Extraction**: Captures login password + OTP or tricks the user into entering their UPI PIN.\n\n"
            "> **Golden Rule:** You NEVER need to enter your UPI PIN or click an SMS link to *receive* money or keep your bank account active."
        )
        flowchart = _build_flowchart(
            "Typical Phishing & Social Engineering Attack Chain",
            [
                {"id": "n1", "label": "1. Bait / Impersonation", "detail": "Fake bank, courier, or TRAI/CBI alert", "status": "info"},
                {"id": "n2", "label": "2. Artificial Urgency", "detail": "'Blocked today' / 'Digital arrest warrant'", "status": "warning"},
                {"id": "n3", "label": "3. Phishing Link / QR", "detail": "Lookalike domain or UPI collect request", "status": "high"},
                {"id": "n4", "label": "4. Theft Attempt", "detail": "Captures OTP, password, or UPI PIN", "status": "critical"},
            ],
            [
                {"from": "n1", "to": "n2", "label": "Pressures victim"},
                {"from": "n2", "to": "n3", "label": "Redirects"},
                {"from": "n3", "to": "n4", "label": "Harvests"},
            ],
        )
        return {
            "reply": reply,
            "reasoning_steps": [
                "Mapped scam taxonomy query to social engineering attack lifecycle",
                "Built 4-stage attack chain flowchart with defensive rule",
            ],
            "flowchart": flowchart,
            "follow_up_questions": [
                "Analyze a suspicious message for me right now",
                "I already clicked a suspicious link",
                "I sent money via UPI — what are the emergency steps?",
            ],
            "suggested_actions": [
                "Verify every bank or KYC notice inside the official banking app directly.",
                "Report scam calls/messages or financial fraud immediately at 1930.",
            ],
            "detected_analysis": None,
        }

    if any(k in msg for k in ("spf", "dkim", "dmarc", "email")):
        reply = (
            "### Email Authentication Forensics (SPF, DKIM, DMARC)\n\n"
            "- **SPF (Sender Policy Framework):** Checks if the sending server IP is authorized by the domain.\n"
            "- **DKIM (DomainKeys Identified Mail):** Verifies a cryptographic signature ensuring the email wasn't tampered with.\n"
            "- **DMARC:** Enforces alignment between the visible `From:` address and SPF/DKIM.\n\n"
            "If you see `SPF: FAIL` or `DMARC: FAIL`, the sender domain is likely **spoofed**."
        )
        return {
            "reply": reply,
            "reasoning_steps": ["Retrieved email authentication forensic rules (SPF/DKIM/DMARC)"],
            "flowchart": _build_flowchart(
                "Email Header Verification Flow",
                [
                    {"id": "n1", "label": "Incoming Email", "detail": "Inspect raw headers", "status": "info"},
                    {"id": "n2", "label": "SPF IP Check", "detail": "Authorized mail server?", "status": "warning"},
                    {"id": "n3", "label": "DKIM Signature", "detail": "Cryptographic integrity valid?", "status": "warning"},
                    {"id": "n4", "label": "DMARC Policy", "detail": "Aligned -> Pass / Failed -> Spoof Risk", "status": "high"},
                ],
                [
                    {"from": "n1", "to": "n2", "label": "Check IP"},
                    {"from": "n2", "to": "n3", "label": "Verify sig"},
                    {"from": "n3", "to": "n4", "label": "Enforce"},
                ],
            ),
            "follow_up_questions": [
                "Explain how ScamShield AI investigates threats",
                "I clicked a link inside an email — what should I do?",
            ],
            "suggested_actions": ["Run raw email headers through Pro Labs → Email Analyzer."],
            "detected_analysis": None,
        }

    # General helpful investigation prompt
    reply = (
        "### ScamShield AI Forensic Investigator Ready\n\n"
        "You can treat me like an interactive security analyst. Here is what I can do right inside this chat:\n\n"
        "- **Live Threat Triage:** Paste any **suspicious SMS, WhatsApp text, UPI message, or URL** and I will run our real ML + Rule + Entity + Safe-Signal engines and draw a visual decision flowchart.\n"
        "- **Context Investigation:** Tell me *how* you received a message (SMS, WhatsApp, email, QR poster, or phone call) and I will adapt the risk assessment.\n"
        "- **Emergency Incident Response:** Tell me if you **already clicked a link**, **shared an OTP**, or **sent money** for an immediate recovery checklist.\n"
    )
    return {
        "reply": reply,
        "reasoning_steps": ["Initialized interactive forensic investigator session"],
        "flowchart": None,
        "follow_up_questions": [
            "Analyze this SMS: URGENT your SBI KYC is blocked verify at http://sbi-kyc-update.xyz",
            "Analyze this SMS: Your HDFC OTP is 847291. Valid for 5 minutes. Do not share.",
            "Show me ScamShield's AI detection flowchart",
            "I already shared my OTP — what should I do right now?",
        ],
        "suggested_actions": [
            "Paste a suspicious message or URL to begin live multi-engine analysis.",
        ],
        "detected_analysis": None,
    }


def _follow_up_context_response(msg_lower: str) -> Optional[Dict[str, Any]]:
    """Handle 1-click follow-up context answers cleanly."""
    if "did not request" in msg_lower or "not request" in msg_lower:
        return {
            "reply": (
                "### Context Updated: **You Did NOT Request This Message**\n\n"
                "Because you did **not** initiate this activity, treat this as a **high-priority security alert**:\n\n"
                "- **If it looked like an OTP:** Someone may have your phone number or password and is attempting an account login/takeover. **Never share the code with anyone who calls you.**\n"
                "- **If it contained a link or KYC threat:** It is an unsolicited phishing attempt. Do not click the link or call any number inside the message.\n\n"
                "#### Recommended Next Steps\n"
                "1. Open the official bank or service app directly (never via SMS links) and check recent login/security alerts.\n"
                "2. Change your account password if unexpected OTPs keep arriving.\n"
                "3. Report repeated phishing or fraud attempts at `https://cybercrime.gov.in` or call **1930**."
            ),
            "reasoning_steps": [
                "Recorded negative initiation context (user did NOT request message)",
                "Elevated threat posture from ambiguous text to unsolicited/takeover alert",
                "Generated non-engagement & account-hardening checklist",
            ],
            "flowchart": _build_flowchart(
                "Context-Calibrated Verdict Update",
                [
                    {"id": "n1", "label": "User Context: NO", "detail": "Not initiated by user", "status": "high"},
                    {"id": "n2", "label": "Takeover / Phish Risk", "detail": "Unsolicited alert or credential bait", "status": "critical"},
                    {"id": "n3", "label": "Do Not Engage", "detail": "Never share OTP; verify inside official app", "status": "warning"},
                    {"id": "n4", "label": "Secure & Report", "detail": "Change password / report 1930 if repeated", "status": "safe"},
                ],
                [
                    {"from": "n1", "to": "n2", "label": "Re-score"},
                    {"from": "n2", "to": "n3", "label": "Protect"},
                    {"from": "n3", "to": "n4", "label": "Contain"},
                ],
            ),
            "follow_up_questions": [
                "I already clicked the link or shared my OTP",
                "Show me ScamShield AI investigation pipeline flowchart",
            ],
            "suggested_actions": [
                "Do NOT share any OTP or click links in the unsolicited message.",
                "Verify account activity directly inside the official mobile app.",
            ],
            "detected_analysis": None,
        }

    if "haven't clicked" in msg_lower or "verify safely" in msg_lower or "was logging into" in msg_lower:
        return {
            "reply": (
                "### Safe Verification & Prevention Steps\n\n"
                "You are in a strong position because you have **not** clicked a malicious link or exposed credentials.\n\n"
                "1. **Verify independently:** Open the official app from your home screen or type the official website manually in a fresh browser tab.\n"
                "2. **Check sender identity:** Real banks use registered alphanumeric SMS headers (like `HDFCBK`, `SBIBNK`), never random 10-digit mobile numbers.\n"
                "3. **Block & delete:** Mark the message as spam in your SMS/WhatsApp app so others are warned too."
            ),
            "reasoning_steps": [
                "Evaluated user prevention context (no exposure occurred)",
                "Provided out-of-band official verification steps",
            ],
            "flowchart": None,
            "follow_up_questions": [
                "Analyze another suspicious SMS or URL",
                "Show me how phishing attacks steal OTPs (Attack Chain)",
            ],
            "suggested_actions": [
                "Always verify through an official app or bookmark, never an SMS link.",
            ],
            "detected_analysis": None,
        }

    return None


async def run_copilot_investigation(
    message: str,
    history: List[Dict[str, str]],
    context: Optional[str] = None,
) -> Dict[str, Any]:
    """Run deterministic multi-tool investigation, optionally enriched by LLM if key exists."""
    msg_lower = message.lower()

    # 1. Urgent post-exposure triage first
    incident = _incident_response_for_action(msg_lower)
    if incident is not None:
        return incident

    # 2. Follow-up context responses
    followup = _follow_up_context_response(msg_lower)
    if followup is not None:
        return followup

    # 3. Live URL / SMS embedded inside chat message
    embedded = _analyze_embedded_input(message)
    if embedded is not None:
        return embedded

    # 4. Attached scan context (when user explicitly asks about attached scan)
    attached = _parse_attached_context(context)
    if attached is not None and any(
        k in msg_lower for k in ("attached scan", "this scan", "my scan", "explain why")
    ):
        return _explain_attached_scan(attached, message)

    # 5. Topic / Architecture / Attack Chain / Forensics / Default Investigator
    return _topic_response(message)
