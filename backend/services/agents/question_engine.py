"""Dynamic, evidence-grounded investigation question engine for SMS, URL, and Screenshot Copilots."""
from __future__ import annotations

import re
from typing import Any, Dict, List, Optional
from urllib.parse import parse_qs, urlparse

from backend.analyzers.sms_classifier import SMSClass, classify_message_type
from backend.models.scan_schemas import AgentQuestion


def _index_evidence(report: Dict[str, Any]) -> Dict[str, str]:
    """Return mapping of ev1 -> type, ev2 -> type, ... for strict grounding."""
    evidence = report.get("evidence") or []
    return {f"ev{i+1}": str(ev.get("type", "indicator")) for i, ev in enumerate(evidence)}


def _find_evidence_ids(ev_map: Dict[str, str], *types: str) -> List[str]:
    wanted = set(types)
    hits = [eid for eid, etype in ev_map.items() if etype in wanted]
    if not hits and ev_map:
        return [next(iter(ev_map.keys()))]
    return hits


def _make_q(
    *,
    qid: str,
    text: str,
    reason: str,
    ev_ids: List[str],
    uncertainty: str,
    impact: str,
    priority: str = "high",
    answer_type: str = "yes_no_notsure",
    options: Optional[List[str]] = None,
) -> AgentQuestion:
    if options is None:
        if answer_type == "yes_no":
            options = ["YES", "NO"]
        elif answer_type == "yes_no_notsure":
            options = ["YES", "NO", "NOT SURE"]
        elif answer_type == "text":
            options = []
        else:
            options = ["YES", "NO", "NOT SURE"]

    legacy_type = {
        "yes_no": "YES_NO",
        "yes_no_notsure": "YES_NO_NOTSURE",
        "choice": "CHOICE",
        "text": "TEXT",
    }.get(answer_type, "YES_NO_NOTSURE")

    return AgentQuestion(
        id=qid,
        text=text,
        reason=reason,
        why_asked=reason,
        related_evidence_ids=ev_ids,
        uncertainty_addressed=uncertainty,
        impact_on_next_step=impact,
        priority=priority,
        answer_type=answer_type,
        type=legacy_type,
        options=options,
    )


def _user_already_compromised(existing_answers: Dict[str, str]) -> bool:
    for k, v in existing_answers.items():
        vl = (v or "").lower()
        kl = k.lower()
        if any(w in vl for w in ("entered otp", "entered password", "entered payment", "shared otp", "sent payment", "paid")):
            return True
        if ("entered" in kl or "opened" in kl or "shared" in kl or "action" in kl) and vl == "yes":
            return True
    return False


def inspect_url_structure(url: str, report: Dict[str, Any]) -> Dict[str, Any]:
    """Extract detailed lexical & structural features from a URL for targeted questioning."""
    normalized = url if "://" in url else f"http://{url}"
    parsed = urlparse(normalized)
    host = (parsed.hostname or "").lower()
    parts = [p for p in host.split(".") if p]
    tld = parts[-1] if len(parts) >= 2 else ""
    subdomain = ".".join(parts[:-2]) if len(parts) > 2 else ""
    path = parsed.path or "/"
    query_params = list(parse_qs(parsed.query).keys())

    evidence_types = {str(e.get("type")) for e in (report.get("evidence") or [])}
    is_ip = "ip_address_host" in evidence_types or (
        len(parts) == 4 and all(p.isdigit() and 0 <= int(p) <= 255 for p in parts)
    )
    is_punycode = "xn--" in host
    is_shortener = "url_shortener" in evidence_types
    has_brand_impersonation = "brand_impersonation" in evidence_types
    has_login_or_payment = any(
        kw in (path + parsed.query + host).lower()
        for kw in ("login", "signin", "verify", "kyc", "password", "otp", "pay", "checkout", "bank", "update")
    )
    is_shopping = any(
        kw in (host + path).lower()
        for kw in ("shop", "store", "deal", "offer", "cart", "mart", "amazon", "flipkart", "order", "sale")
    )
    is_download = "risky_download_extension" in evidence_types or path.lower().endswith(
        (".apk", ".exe", ".msi", ".bat", ".scr", ".jar", ".dmg")
    )
    ti_list = report.get("threat_intelligence") or []
    ti_ok = [t for t in ti_list if str(t.get("query_status", "")).upper() == "OK"]
    ti_malicious = any(t.get("known_malicious") for t in ti_ok)

    brand_target = ""
    for ev in report.get("evidence") or []:
        if ev.get("type") == "brand_impersonation":
            m = re.search(r"brand '([^']+)'", str(ev.get("description", "")))
            if m:
                brand_target = m.group(1)
                break

    return {
        "full_url": url,
        "scheme": (parsed.scheme or "http").lower(),
        "domain": host,
        "subdomain": subdomain,
        "tld": tld,
        "path": path,
        "query_params": query_params,
        "is_ip": is_ip,
        "is_punycode": is_punycode,
        "is_shortener": is_shortener,
        "has_brand_impersonation": has_brand_impersonation,
        "brand_target": brand_target,
        "has_login_or_payment": has_login_or_payment,
        "is_shopping": is_shopping,
        "is_download": is_download,
        "ti_available": len(ti_ok) > 0,
        "ti_malicious": ti_malicious,
    }


def generate_sms_questions(
    *,
    raw_input: str,
    report: Dict[str, Any],
    evidence_bundle: Dict[str, Any],
    existing_answers: Dict[str, str],
) -> List[AgentQuestion]:
    if _user_already_compromised(existing_answers):
        return []

    ev_map = _index_evidence(report)
    entities = evidence_bundle.get("entities") or {}
    safe_signals = evidence_bundle.get("safe_signals") or {}
    sms_class_str = str(evidence_bundle.get("sms_class") or classify_message_type(raw_input).value)
    lower = raw_input.lower()

    company = entities.get("company_name") or ""
    amount = entities.get("amount") or ""
    all_amounts = entities.get("all_amounts") or []
    otp_code = entities.get("otp_code") or ""
    urls = report.get("extracted_urls") or entities.get("urls") or []
    phone_numbers = entities.get("phone_numbers") or []
    safe_found = safe_signals.get("safe_signals_found") or []

    questions: List[AgentQuestion] = []

    # 1a. Dropper APK Malware / Fake e-Challan / Parivahan / Bill App
    if sms_class_str == SMSClass.APK_MALWARE_SCAM.value:
        ev_apk = _find_evidence_ids(ev_map, "apk_malware_lure", "external_link_usage")
        questions.extend([
            _make_q(
                qid="apk_installed",
                text="Have you already downloaded or installed the .apk file or app mentioned in this message?",
                reason="CERT-In warns that .apk files sent over SMS/WhatsApp (such as RTO Challan.apk or MParivahan.apk) steal banking OTPs and SMS.",
                ev_ids=ev_apk,
                uncertainty="Whether malicious dropper APK is already on the device.",
                impact="YES triggers immediate malware removal, airplane-mode disconnect, and bank lock.",
                answer_type="yes_no",
            ),
            _make_q(
                qid="apk_source",
                text="Did you check your official Parivahan / transport or utility portal directly instead of installing this file?",
                reason="Indian government portals and banks never send installable .apk files over chat or SMS.",
                ev_ids=ev_apk,
                uncertainty="Whether the user verified through official portal.",
                impact="Reinforces never opening SMS-delivered APK files.",
                answer_type="yes_no_notsure",
            ),
        ])

    # 1b. Remote Access / Dialer Call-Forwarding (*401# / AnyDesk / Screen Share)
    elif sms_class_str == SMSClass.REMOTE_ACCESS_TRAP.value:
        ev_rem = _find_evidence_ids(ev_map, "remote_access_dialer_trap")
        questions.extend([
            _make_q(
                qid="remote_acted",
                text="Have you already dialed a code like *401# / **21* or installed AnyDesk / TeamViewer / shared your screen?",
                reason="Dialer codes like *401# silently forward your incoming OTP calls to an attacker's phone.",
                ev_ids=ev_rem,
                uncertainty="Whether call forwarding or remote access is active right now.",
                impact="YES immediately provides ##002# disable code + 1930 escalation.",
                answer_type="yes_no",
            ),
            _make_q(
                qid="remote_who",
                text="Did a caller claiming to be from a bank, courier, or electricity department instruct you to do this?",
                reason="No genuine support team ever asks customers to dial *401# or install remote-desktop tools.",
                ev_ids=ev_rem,
                uncertainty="Caller pretext.",
                impact="Confirms active social-engineering attack.",
                answer_type="yes_no_notsure",
            ),
        ])

    # 1c. Electricity Disconnection Tonight
    elif sms_class_str == SMSClass.UTILITY_DISCONNECTION_SCAM.value:
        ev_elec = _find_evidence_ids(ev_map, "utility_tax_upi_scam", "urgency", "external_link_usage")
        questions.extend([
            _make_q(
                qid="elec_app",
                text="Does your official electricity board app or recent bill show any pending arrears?",
                reason="Scammers send 'power will be cut tonight' threats with fake numbers or links like bill-update domains.",
                ev_ids=ev_elec,
                uncertainty="Whether an actual unpaid electricity bill exists.",
                impact="Confirms whether threat is completely fabricated.",
                answer_type="yes_no_notsure",
            ),
            _make_q(
                qid="elec_acted",
                text=(
                    f"Have you called {phone_numbers[0]} or opened the link / paid any amount?"
                    if phone_numbers
                    else "Have you called the number, clicked the link, or paid any amount?"
                ),
                reason="Victims calling the number are often tricked into installing remote-access apps or paying fake fees.",
                ev_ids=ev_elec,
                uncertainty="Exposure status.",
                impact="YES triggers immediate containment and 1930 guidance.",
                answer_type="yes_no",
            ),
        ])

    # 1. Bank account suspension / KYC threat
    elif sms_class_str == SMSClass.KYC_SCAM.value or (
        ("kyc" in lower or "account" in lower) and any(w in lower for w in ("block", "suspend", "expir", "freeze"))
    ):
        bank_label = company or "this bank"
        ev_kyc = _find_evidence_ids(ev_map, "kyc_banking", "fear_intimidation", "urgency")
        ev_link = _find_evidence_ids(ev_map, "external_link_usage", "credential_request")
        questions.extend([
            _make_q(
                qid="kyc_has_account",
                text=(
                    f"Do you currently have an account with {bank_label}, or is this message claiming to represent a bank you do not use?"
                    if company
                    else "Do you actually hold an account with the bank or service named in this message?"
                ),
                reason="Scammers send bulk KYC threats hoping to hit real customers of major banks.",
                ev_ids=ev_kyc,
                uncertainty="Whether the user is even a customer of the claimed institution.",
                impact="No account with claimed bank strongly indicates mass-targeted phishing.",
                answer_type="choice",
                options=[f"Yes, I use {bank_label}", "No, I don't have an account", "Not sure"],
            ),
            _make_q(
                qid="kyc_q1",
                text=f"Did you receive any official KYC notification inside {bank_label}'s official mobile app or verified portal?",
                reason="Legitimate banks show KYC alerts inside their authenticated app rather than forcing urgent SMS links.",
                ev_ids=ev_kyc,
                uncertainty="Whether an authentic in-app KYC notice exists.",
                impact="No official in-app notice reinforces phishing likelihood.",
                answer_type="yes_no_notsure",
            ),
            _make_q(
                qid="kyc_creds",
                text=(
                    f"Does the linked page ({urls[0]}) ask you to enter your account number, ATM PIN, password, or OTP?"
                    if urls
                    else "Does the message ask you to submit your account number, ATM PIN, password, or OTP?"
                ),
                reason="Credential harvesting is the core objective of fake KYC warnings.",
                ev_ids=ev_link,
                uncertainty="Whether sensitive banking credentials are being solicited.",
                impact="Credential requests confirm active phishing.",
                answer_type="yes_no_notsure",
            ),
            _make_q(
                qid="kyc_q2",
                text=(
                    f"Have you already opened '{urls[0]}' or submitted any banking details?"
                    if urls
                    else "Have you already replied, called back, or submitted any banking details?"
                ),
                reason="Determines whether prevention advice or immediate account-compromise containment is needed.",
                ev_ids=ev_link,
                uncertainty="Whether user exposure has already occurred.",
                impact="Triggers immediate password reset and 1930 escalation if YES.",
                answer_type="yes_no",
            ),
        ])

    # 2. OTP message (never assume scam because of "OTP")
    elif sms_class_str == SMSClass.OTP_AUTHENTICATION.value:
        svc = company or "this service"
        ev_otp = _find_evidence_ids(ev_map, "otp_targeting", "impersonation")
        questions.extend([
            _make_q(
                qid="otp_q1",
                text=f"Did you attempt to log in to {svc} or request a verification code{f' ({otp_code})' if otp_code else ''} recently?",
                reason="Distinguishes a normal user-requested login OTP from an unexpected authentication attempt.",
                ev_ids=ev_otp,
                uncertainty="Whether the OTP was user-initiated.",
                impact="YES lowers risk (with safe signals); NO triggers Unexpected OTP alert.",
                answer_type="yes_no_notsure",
            ),
            _make_q(
                qid="otp_q2",
                text=f"Did you receive this OTP right after entering your phone number on {svc}'s official app or website?",
                reason="Confirms timing and whether you directly interacted with the authentic service.",
                ev_ids=ev_otp,
                uncertainty="Whether the OTP matches the user's immediate session.",
                impact="Supports legitimate authentication if matched.",
                answer_type="yes_no_notsure",
            ),
            _make_q(
                qid="otp_burst",
                text="Have you received multiple unexpected OTP messages within a short period?",
                reason="Repeated unsolicited OTPs can indicate automated credential-stuffing or account-takeover attempts.",
                ev_ids=ev_otp,
                uncertainty="Whether this is an isolated typo or repeated takeover probing.",
                impact="YES escalates account-security hardening steps.",
                answer_type="yes_no",
            ),
            _make_q(
                qid="otp_q3",
                text="Did anyone call or message you asking you to read out, share, or forward this OTP?",
                reason="OTP theft happens when a social engineer persuades you to hand over an otherwise real OTP.",
                ev_ids=ev_otp,
                uncertainty="Whether social engineering around the OTP is occurring.",
                impact="YES confirms active OTP theft attempt.",
                answer_type="yes_no",
            ),
        ])
        if urls:
            questions[2] = _make_q(
                qid="otp_q4",
                text=f"This OTP message includes a link ({urls[0]}). Is it directing you to enter the OTP on that link?",
                reason="Standard login OTPs do not ask you to verify via an untrusted external URL.",
                ev_ids=_find_evidence_ids(ev_map, "external_link_usage", "otp_targeting"),
                uncertainty="Whether the link is capturing OTPs.",
                impact="YES raises risk sharply toward credential phishing.",
                answer_type="yes_no",
            )

    # 3. Prize / Reward scam
    elif sms_class_str == SMSClass.PRIZE_LOTTERY_SCAM.value:
        prize_amt = all_amounts[0] if all_amounts else (amount or "this prize")
        fee_amt = all_amounts[1] if len(all_amounts) > 1 else ""
        ev_rew = _find_evidence_ids(ev_map, "reward_manipulation", "financial_pressure")
        questions.extend([
            _make_q(
                qid="prize_q1",
                text=f"Did you participate in any official contest or promotion related to this {prize_amt} prize?",
                reason="You cannot win a legitimate draw or promotion that you never entered.",
                ev_ids=ev_rew,
                uncertainty="Whether the user actually entered a contest.",
                impact="NO confirms unsolicited reward lure.",
                answer_type="yes_no",
            ),
            _make_q(
                qid="prize_org",
                text="Which specific organization claims to be providing this reward?",
                reason="Checking the claimed sponsor helps verify whether any real promotion exists.",
                ev_ids=ev_rew,
                uncertainty="Identity of claimed reward sponsor.",
                impact="Allows user to verify via official channels.",
                answer_type="text",
                options=[],
            ),
            _make_q(
                qid="prize_fee",
                text=(
                    f"Are they asking you to pay a processing fee (such as {fee_amt}), tax, or verification charge before releasing the reward?"
                    if fee_amt
                    else "Are they asking you to pay an advance processing fee, tax, or verification charge to claim it?"
                ),
                reason="Advance-fee payment before prize payout is a hallmark of lottery/reward scams.",
                ev_ids=_find_evidence_ids(ev_map, "financial_pressure", "reward_manipulation"),
                uncertainty="Presence of advance-fee fraud.",
                impact="YES confirms advance-fee scam.",
                answer_type="yes_no",
            ),
            _make_q(
                qid="prize_terms",
                text="Did they provide an official website and independently verifiable terms and conditions?",
                reason="Legitimate promotions publish verifiable terms on an official domain.",
                ev_ids=ev_rew,
                uncertainty="Whether verifiable promotion terms exist.",
                impact="NO reinforces scam assessment.",
                answer_type="yes_no_notsure",
            ),
        ])

    # 4. Delivery / Parcel scam
    elif sms_class_str == SMSClass.DELIVERY_UPDATE.value:
        ev_del = _find_evidence_ids(ev_map, "impersonation", "external_link_usage", "financial_pressure")
        questions.extend([
            _make_q(
                qid="delivery_q1",
                text="Are you currently expecting a parcel or courier delivery?",
                reason="Delivery scams exploit people expecting online orders.",
                ev_ids=ev_del,
                uncertainty="Whether the user actually ordered anything.",
                impact="NO strongly indicates an unsolicited delivery lure.",
                answer_type="yes_no_notsure",
            ),
            _make_q(
                qid="del_tracking",
                text=(
                    f"Does the message come from a courier you used ({company}) with a valid tracking ID you recognize?"
                    if company
                    else "Does the message mention the exact courier company and tracking number from your order?"
                ),
                reason="Fake parcel alerts omit real order details or spoof courier names.",
                ev_ids=ev_del,
                uncertainty="Whether order/tracking details match user's actual purchase.",
                impact="Mismatch indicates spoofed delivery notice.",
                answer_type="yes_no_notsure",
            ),
            _make_q(
                qid="del_domain",
                text=(
                    f"Does the link '{urls[0]}' match the delivery company's verified official website?"
                    if urls
                    else "Does any link or contact in the message belong to the courier's official domain?"
                ),
                reason="Phishers use lookalike domains for ₹5–₹50 rescheduling fee pages.",
                ev_ids=_find_evidence_ids(ev_map, "external_link_usage"),
                uncertainty="Whether link matches the courier's real domain.",
                impact="NO raises phishing risk.",
                answer_type="yes_no_notsure",
            ),
            _make_q(
                qid="delivery_q2",
                text=(
                    f"Is the message or website asking for {amount or 'a small payment'} using your card details or UPI PIN?"
                ),
                reason="The ₹5 rescheduling fee lure is designed to steal credit/debit card details and OTPs.",
                ev_ids=_find_evidence_ids(ev_map, "financial_pressure", "credential_request"),
                uncertainty="Whether card/payment credentials are requested.",
                impact="YES signals high credential-harvesting risk.",
                answer_type="yes_no",
            ),
        ])

    # 5. Legitimate / Bank Transaction Alert
    elif sms_class_str in (SMSClass.BANK_TRANSACTION.value, SMSClass.BANK_ALERT_LEGITIMATE.value):
        amt_txt = f"approximately {amount}" if amount else "this amount"
        ev_txn = _find_evidence_ids(ev_map, "impersonation", "kyc_banking")
        if amount or company or urls:
            questions.extend([
                _make_q(
                    qid="bank_q1",
                    text=f"Did you recently make or expect a payment/transaction for {amt_txt}?",
                    reason="Confirms whether this alert matches an authorized transaction.",
                    ev_ids=ev_txn,
                    uncertainty="Whether the transaction was authorized by the user.",
                    impact="NO warns of possible unauthorized debit.",
                    answer_type="yes_no_notsure",
                ),
                _make_q(
                    qid="bank_recognize",
                    text=f"Do you recognize the merchant, recipient, or account{f' ({company})' if company else ''} shown in this notification?",
                    reason="Checks whether the counterparty aligns with your activity.",
                    ev_ids=ev_txn,
                    uncertainty="Counterparty recognition.",
                    impact="Unrecognized merchant warrants checking official bank statement.",
                    answer_type="yes_no_notsure",
                ),
                _make_q(
                    qid="bank_channel",
                    text="Did this alert arrive from your bank's usual verified SMS sender header (without suspicious links)?",
                    reason="Real transaction alerts arrive from registered alphanumeric bank headers.",
                    ev_ids=ev_txn,
                    uncertainty="Whether sender channel matches historical bank alerts.",
                    impact="Helps validate authenticity without visiting links.",
                    answer_type="yes_no_notsure",
                ),
            ])

    # 6a. UPI Refund / Collect Request / Income Tax Refund
    elif sms_class_str == SMSClass.UPI_PAYMENT.value:
        ev_upi = _find_evidence_ids(ev_map, "utility_tax_upi_scam", "financial_pressure", "external_link_usage")
        questions.extend([
            _make_q(
                qid="upi_pin_asked",
                text="Does this message or caller ask you to enter your UPI PIN, scan a QR code, or approve a 'Collect Request' to receive a refund/payment?",
                reason="DoT Advisory: Entering a UPI PIN or approving a collect request ALWAYS sends money OUT — you never enter a PIN to receive money.",
                ev_ids=ev_upi,
                uncertainty="Whether a PIN/collect trap is involved.",
                impact="YES immediately confirms UPI refund/collect fraud.",
                answer_type="yes_no_notsure",
            ),
            _make_q(
                qid="upi_official",
                text="Have you verified this refund or transaction independently inside your official UPI / Income Tax portal rather than through SMS links?",
                reason="Official refunds credit automatically to your bank account without asking for PIN/OTP verification.",
                ev_ids=ev_upi,
                uncertainty="Independent portal verification.",
                impact="Helps prevent fake tax/cashback phishing.",
                answer_type="yes_no_notsure",
            ),
            _make_q(
                qid="fin_clicked",
                text="Have you already entered your UPI PIN, approved a collect request, or clicked a link?",
                reason="Determines whether immediate 1930 helpline escalation is required.",
                ev_ids=ev_upi,
                uncertainty="User exposure state.",
                impact="YES escalates immediately to 1930 reporting steps.",
                answer_type="yes_no",
            ),
        ])

    # 6. Job / Investment / Loan / Government
    elif sms_class_str in (SMSClass.JOB_SCAM.value, SMSClass.LOAN_SCAM.value, SMSClass.INVESTMENT_SCAM.value):
        ev_fin = _find_evidence_ids(ev_map, "financial_pressure", "reward_manipulation", "impersonation")
        questions.extend([
            _make_q(
                qid="gen_q1",
                text=(
                    f"Did you directly apply on an official portal for this {sms_class_str.replace('_', ' ').lower()}, or did someone contact you unexpectedly?"
                ),
                reason="Unsolicited job, instant loan, or investment offers are frequent fraud funnels.",
                ev_ids=ev_fin,
                uncertainty="How the offer originated.",
                impact="Unsolicited contact increases fraud probability.",
                answer_type="choice",
                options=["Applied officially", "Contacted unexpectedly", "Not sure"],
            ),
            _make_q(
                qid="action_q1",
                text=(
                    f"Are they asking you to pay an upfront fee{f' ({amount})' if amount else ''}, approve a UPI collect request, or deposit money to unlock earnings?"
                ),
                reason="Legitimate employers and lenders do not charge advance registration fees via personal UPI.",
                ev_ids=ev_fin,
                uncertainty="Presence of upfront payment or collect-request lure.",
                impact="YES confirms high-risk financial scam indicator.",
                answer_type="yes_no",
            ),
            _make_q(
                qid="fin_clicked",
                text="Have you already sent any money, shared Aadhaar/PAN documents, or clicked a link in this message?",
                reason="Determines whether financial recovery steps (1930) are needed.",
                ev_ids=ev_fin,
                uncertainty="Whether user already suffered exposure.",
                impact="YES escalates immediately to 1930 reporting steps.",
                answer_type="yes_no",
            ),
        ])

    # 7. Phishing Link SMS
    elif sms_class_str == SMSClass.PHISHING_LINK_SMS.value or urls:
        ev_url = _find_evidence_ids(ev_map, "external_link_usage", "urgency", "credential_request")
        target_url = urls[0] if urls else "the link in this message"
        questions.extend([
            _make_q(
                qid="phish_q1",
                text=f"Were you expecting to receive '{target_url}'{f' from {company}' if company else ''}?",
                reason="Unexpected links coupled with urgent calls to action are common smishing patterns.",
                ev_ids=ev_url,
                uncertainty="Whether the link was solicited.",
                impact="NO increases phishing concern.",
                answer_type="yes_no_notsure",
            ),
            _make_q(
                qid="phish_creds",
                text=f"If you saw '{target_url}', does it ask you to sign in, verify KYC, or make a payment?",
                reason="Identifies whether credential or payment harvesting is taking place.",
                ev_ids=ev_url,
                uncertainty="Purpose of the embedded link.",
                impact="YES flags active credential/payment phishing.",
                answer_type="yes_no_notsure",
            ),
            _make_q(
                qid="action_clicked",
                text=f"Have you already opened '{target_url}' or entered any information on it?",
                reason="Determines whether immediate containment steps are required.",
                ev_ids=ev_url,
                uncertainty="User exposure state.",
                impact="YES triggers containment steps.",
                answer_type="yes_no",
            ),
        ])

    # 8. Benign Promotional or Clean Message with no suspicious indicators -> do NOT force unnecessary questions!
    elif sms_class_str == SMSClass.GENERAL_PROMOTIONAL.value or (
        int(report.get("risk_score", 0)) < 35 and not report.get("evidence")
    ):
        return []

    else:
        if phone_numbers or safe_found or report.get("evidence"):
            questions.append(
                _make_q(
                    qid="gen_q1",
                    text=(
                        f"Were you expecting this message{f' referencing {company}' if company else ''}?"
                    ),
                    reason="Clarifies whether the communication is solicited.",
                    ev_ids=list(ev_map.keys())[:2],
                    uncertainty="Origin and expectation of message.",
                    impact="Helps distinguish benign updates from unsolicited lures.",
                    answer_type="yes_no_notsure",
                )
            )

    return [q for q in questions if q.id not in existing_answers][:4]


def generate_url_questions(
    *,
    raw_url: str,
    report: Dict[str, Any],
    evidence_bundle: Dict[str, Any],
    existing_answers: Dict[str, str],
) -> List[AgentQuestion]:
    if _user_already_compromised(existing_answers):
        return []

    ev_map = _index_evidence(report)
    info = inspect_url_structure(raw_url, report)
    domain = info["domain"] or raw_url
    well_known_safe = {
        "wikipedia.org", "google.com", "github.com", "microsoft.com",
        "apple.com", "mozilla.org", "python.org", "amazon.com", "amazon.in",
        "hdfcbank.com", "sbi.co.in", "onlinesbi.sbi", "icicibank.com",
    }
    if (
        info["scheme"] == "https"
        and len(ev_map) == 0
        and any(domain == d or domain.endswith("." + d) for d in well_known_safe)
    ):
        return []
    questions: List[AgentQuestion] = []

    # 1. Brand Impersonation / Bank Login Impersonation
    if info["has_brand_impersonation"] or (
        info["has_login_or_payment"] and any(b in domain for b in ("sbi", "hdfc", "icici", "axis", "paytm", "paypal", "bank"))
    ):
        brand = info["brand_target"] or "a bank or trusted brand"
        ev_ids = _find_evidence_ids(ev_map, "brand_impersonation", "suspicious_keywords", "no_https")
        puny_note = " — punycode/IDN lookalike characters detected" if info["is_punycode"] else ""
        questions.extend([
            _make_q(
                qid="url_source",
                text=f"Where did you receive '{domain}' (which resembles {brand}{puny_note}): SMS, WhatsApp, email, an ad, or somewhere else?",
                reason="Impersonated login URLs distributed via SMS/WhatsApp/ads indicate active phishing campaigns.",
                ev_ids=ev_ids,
                uncertainty="Delivery vector of the lookalike domain.",
                impact="Unsolicited SMS/WhatsApp delivery reinforces impersonation risk.",
                answer_type="choice",
                options=["SMS", "WhatsApp", "Email", "Advertisement", "Other"],
            ),
            _make_q(
                qid="url_block_claim",
                text="Does the message with this link claim your account will be blocked or suspended unless you log in?",
                reason="Fear-based urgency combined with a lookalike login path is a classic banking phishing tactic.",
                ev_ids=ev_ids,
                uncertainty="Presence of urgency/blocking pretext.",
                impact="YES confirms high-confidence social engineering.",
                answer_type="yes_no_notsure",
            ),
            _make_q(
                qid="url_expected",
                text=f"Were you already trying to sign in to {brand} when you received this link?",
                reason="Checks whether the link appeared unexpectedly or during a user-initiated action.",
                ev_ids=ev_ids,
                uncertainty="Whether sign-in was user-initiated.",
                impact="NO indicates unsolicited phishing bait.",
                answer_type="yes_no_notsure",
            ),
            _make_q(
                qid="url_action",
                text="Have you already entered your customer ID, password, card details, or OTP on this page?",
                reason="Determines whether immediate account lockdown and 1930 reporting are needed.",
                ev_ids=ev_ids,
                uncertainty="Credential exposure status.",
                impact="Credential entry triggers immediate containment steps.",
                answer_type="choice",
                options=["Not clicked", "Opened link only", "Entered password / OTP", "Entered payment details"],
            ),
        ])

    # 2. URL Shortener
    elif info["is_shortener"]:
        ev_ids = _find_evidence_ids(ev_map, "url_shortener")
        questions.extend([
            _make_q(
                qid="short_sender",
                text=f"Who sent you the shortened link '{domain}' (the final destination has not been verified)?",
                reason="Shortened links obscure the true destination domain until resolved.",
                ev_ids=ev_ids,
                uncertainty="Trustworthiness of the sender behind the shortener.",
                impact="Unknown sender increases redirect risk.",
                answer_type="text",
                options=[],
            ),
            _make_q(
                qid="short_promise",
                text="What did the sender say you would find after opening this shortened link?",
                reason="Compares promised content (e.g., delivery, refund, prize) against known scam lures.",
                ev_ids=ev_ids,
                uncertainty="Pretext used for the shortened link.",
                impact="Financial/KYC promises raise phishing likelihood.",
                answer_type="text",
                options=[],
            ),
            _make_q(
                qid="short_expected",
                text=f"Were you expecting a shortened link ({domain}) from this person or organization?",
                reason="Legitimate banks and major portals rarely send sensitive links through public URL shorteners.",
                ev_ids=ev_ids,
                uncertainty="Whether shortener usage makes sense here.",
                impact="NO increases caution against clicking.",
                answer_type="yes_no_notsure",
            ),
            _make_q(
                qid="url_action",
                text="Have you already opened this shortened link or entered any personal information?",
                reason="Checks if any interaction or data exposure already took place.",
                ev_ids=ev_ids,
                uncertainty="User exposure state.",
                impact="Triggers containment if opened/submitted.",
                answer_type="choice",
                options=["Not clicked", "Opened link only", "Entered password / OTP", "Entered payment details"],
            ),
        ])

    # 3. IP-address or Punycode URL
    elif info["is_ip"] or info["is_punycode"]:
        ev_ids = _find_evidence_ids(ev_map, "ip_address_host", "no_https", "suspicious_keywords")
        tech_desc = (
            f"raw IP address '{domain}'"
            if info["is_ip"]
            else f"Punycode/IDN domain '{domain}' (`xn--`)"
        )
        questions.extend([
            _make_q(
                qid="tech_expected",
                text=f"This URL uses a {tech_desc} instead of a standard organization domain. Were you expecting a local/technical link like this?",
                reason="Public banking, shopping, or government portals do not operate over raw IP URLs or deceptive IDN lookalikes.",
                ev_ids=ev_ids,
                uncertainty="Whether this is an internal dev/router IP vs external scam link.",
                impact="NO confirms high structural risk.",
                answer_type="yes_no_notsure",
            ),
            _make_q(
                qid="tech_source",
                text=f"Who sent you '{domain}' and what are they asking you to log in to or download?",
                reason="IP-hosted URLs are frequently used for phishing pages or `.apk` malware drops.",
                ev_ids=ev_ids,
                uncertainty="Purpose and sender of technical URL.",
                impact="Helps assess credential vs malware risk.",
                answer_type="text",
                options=[],
            ),
            _make_q(
                qid="url_action",
                text="Have you already opened this URL, downloaded a file, or entered credentials?",
                reason="Determines whether malware or credential containment is required.",
                ev_ids=ev_ids,
                uncertainty="Exposure status.",
                impact="Triggers containment steps if exposed.",
                answer_type="choice",
                options=["Not clicked", "Opened link only", "Entered password / OTP", "Entered payment details"],
            ),
        ])

    # 4. Unfamiliar Shopping / Store URL
    elif info["is_shopping"]:
        ev_ids = _find_evidence_ids(ev_map, "no_https", "suspicious_keywords")
        questions.extend([
            _make_q(
                qid="shop_discovery",
                text=f"Did you discover '{domain}' through a social media advertisement or a direct recommendation?",
                reason="Many fake e-commerce stores run sponsored social media ads with deep discounts.",
                ev_ids=ev_ids,
                uncertainty="How the store was discovered.",
                impact="Ad-driven unfamiliar stores require merchant verification.",
                answer_type="choice",
                options=["Social media ad", "WhatsApp / SMS forward", "Search engine", "Direct recommendation"],
            ),
            _make_q(
                qid="shop_prices",
                text=f"Is '{domain}' offering prices unusually lower than established stores?",
                reason="Unrealistically low prices are a primary bait on fake shopping sites.",
                ev_ids=ev_ids,
                uncertainty="Presence of unrealistically discounted pricing.",
                impact="YES signals potential e-commerce fraud.",
                answer_type="yes_no_notsure",
            ),
            _make_q(
                qid="shop_upi",
                text="Does it request advance payment through a personal UPI ID or personal bank account instead of a verified gateway?",
                reason="Scam storefronts ask for direct personal UPI transfers to avoid payment-gateway buyer protection.",
                ev_ids=ev_ids,
                uncertainty="Payment method risk.",
                impact="YES indicates strong non-delivery scam risk.",
                answer_type="yes_no_notsure",
            ),
            _make_q(
                qid="shop_contact",
                text="Does it provide verifiable business contact details, GST/address, and clear return policies?",
                reason="Verifiable merchant identity is critical before paying on an unfamiliar domain.",
                ev_ids=ev_ids,
                uncertainty="Merchant verifiability.",
                impact="NO advises against advance payment.",
                answer_type="yes_no_notsure",
            ),
        ])

    # 4b. Direct Executable / APK Download URL
    elif info["is_download"]:
        ev_ids = _find_evidence_ids(ev_map, "risky_download_extension", "no_https")
        questions.extend([
            _make_q(
                qid="dl_expected",
                text=f"Were you expecting to download an app/installer file (such as .apk or .exe) from '{domain}'?",
                reason="Downloading `.apk` or executable files outside official app stores is a common mobile malware delivery vector.",
                ev_ids=ev_ids,
                uncertainty="Whether the file download was intentionally requested.",
                impact="NO strongly indicates an unwanted malware dropper.",
                answer_type="yes_no_notsure",
            ),
            _make_q(
                qid="dl_sender",
                text=f"Who sent you this file download link ({domain}) and what do they claim it installs?",
                reason="Fake bank support, courier, or reward scams often disguise spyware as official `.apk` updates.",
                ev_ids=ev_ids,
                uncertainty="Sender pretext for requesting installation.",
                impact="Helps verify whether the installer matches an official store listing.",
                answer_type="text",
                options=[],
            ),
            _make_q(
                qid="dl_installed",
                text="Have you already downloaded or installed the file on your device?",
                reason="Installing an unknown `.apk` requires immediate removal and permission review.",
                ev_ids=ev_ids,
                uncertainty="Device compromise state.",
                impact="YES triggers malware containment steps.",
                answer_type="yes_no",
            ),
        ])

    # 5. Normal HTTPS / Unfamiliar Domain with No Known Threat Match
    else:
        ev_ids = _find_evidence_ids(ev_map, "suspicious_keywords", "no_https", "excessive_subdomains")
        # If normal well-known HTTPS with 0 rule flags, ask at most 2 concise checks (or 3 if unfamiliar)
        questions.extend([
            _make_q(
                qid="unmatched_org",
                text=f"What service or organization do you expect '{domain}' to represent?",
                reason="Threat intelligence could not confirm safety, so verifying the expected brand vs actual domain matters.",
                ev_ids=ev_ids,
                uncertainty="Whether domain matches the organization the user expects.",
                impact="Mismatch between expected brand and domain reveals lookalike deception.",
                answer_type="text",
                options=[],
            ),
            _make_q(
                qid="unmatched_urgent",
                text=f"Did someone send you '{domain}' with an urgent request (account issue, reward, or overdue payment)?",
                reason="Urgency from a sender is a key indicator even when a newly created domain is not in threat feeds yet.",
                ev_ids=ev_ids,
                uncertainty="Whether urgency accompanied the link.",
                impact="YES raises social-engineering concern.",
                answer_type="yes_no_notsure",
            ),
            _make_q(
                qid="unmatched_creds",
                text=f"Are you planning to enter login credentials, OTPs, or payment details on '{domain}'?",
                reason="Because newly registered domains can bypass blocklists, extra caution is needed before entering secrets.",
                ev_ids=ev_ids,
                uncertainty="Sensitivity of planned interaction.",
                impact="YES advises verifying domain ownership independently first.",
                answer_type="yes_no",
            ),
        ])

    return [q for q in questions if q.id not in existing_answers][:4]


def generate_screenshot_questions(
    *,
    raw_input: str,
    report: Dict[str, Any],
    evidence_bundle: Dict[str, Any],
    ocr_confidence: Optional[float],
    existing_answers: Dict[str, str],
) -> List[AgentQuestion]:
    if _user_already_compromised(existing_answers):
        return []

    ev_map = _index_evidence(report)
    ocr_text = (evidence_bundle.get("ocr_text") or raw_input or "").strip()
    lower = ocr_text.lower()
    entities = evidence_bundle.get("entities") or {}
    company = entities.get("company_name") or ""
    amount = entities.get("amount") or ""
    txn_ref = entities.get("transaction_ref") or ""
    urls = report.get("extracted_urls") or entities.get("urls") or []
    phones = entities.get("phone_numbers") or []

    questions: List[AgentQuestion] = []

    # 1. Low-quality / unreadable OCR
    if len(ocr_text) < 12 or "[screenshot:" in lower or (ocr_confidence is not None and ocr_confidence < 45):
        questions.extend([
            _make_q(
                qid="ss_app",
                text="Text extraction from this image was limited or unclear. Which app or screen did you capture this screenshot from?",
                reason="When OCR cannot read enough text reliably, knowing the source app avoids false conclusions.",
                ev_ids=list(ev_map.keys())[:1],
                uncertainty="Source application and context missing due to low OCR readability.",
                impact="Helps guide manual visual checks without inventing text.",
                answer_type="choice",
                options=["SMS App", "WhatsApp / Telegram", "UPI / Payment App", "Browser / Email"],
            ),
            _make_q(
                qid="ss_payment_or_creds",
                text="Does the image show a payment receipt, a QR code, an urgent account warning, or a login link?",
                reason="Identifies what visual claim is present even when OCR confidence is low.",
                ev_ids=list(ev_map.keys())[:1],
                uncertainty="Visual content type not captured by OCR.",
                impact="Directs relevant safety checks for payments vs links.",
                answer_type="choice",
                options=["Payment receipt", "QR code", "Account/KYC warning", "Normal chat / Other"],
            ),
        ])
        return [q for q in questions if q.id not in existing_answers][:4]

    # 2. Payment confirmation screenshot (Fake payment proof scam)
    if any(w in lower for w in ("payment successful", "paid successfully", "money sent", "credited to", "txn", "utr")) and (
        amount or "₹" in lower or "rs" in lower or "upi" in lower
    ):
        ev_ids = _find_evidence_ids(ev_map, "financial_pressure", "impersonation")
        amt_txt = amount or "this payment"
        questions.extend([
            _make_q(
                qid="ss_pay_role",
                text=f"Are you the person who sent/received {amt_txt}, or is someone showing you this screenshot as proof of payment?",
                reason="Scammers frequently send edited 'Payment Successful' screenshots to sellers before goods are handed over.",
                ev_ids=ev_ids,
                uncertainty="Whether the screenshot is presented by a third party as proof.",
                impact="Proof-of-payment screenshots must never replace checking your own bank/UPI ledger.",
                answer_type="choice",
                options=["Someone showed me as proof", "I received/sent it myself", "Not sure"],
            ),
            _make_q(
                qid="ss_pay_history",
                text=f"Has {amt_txt} actually appeared inside your own bank or UPI app transaction history?",
                reason="A screenshot alone cannot prove a payment settled in your account.",
                ev_ids=ev_ids,
                uncertainty="Independent ledger confirmation in user's own app.",
                impact="NO strongly indicates a fake payment-confirmation screenshot.",
                answer_type="yes_no_notsure",
            ),
            _make_q(
                qid="ss_pay_ref",
                text=(
                    f"Can you verify the reference ID ({txn_ref}) directly inside your official payment app?"
                    if txn_ref
                    else "Does the screenshot show a UTR / transaction reference number you can verify inside your official payment app?"
                ),
                reason="Edited receipts often omit valid UTR numbers or reuse old transaction IDs.",
                ev_ids=ev_ids,
                uncertainty="Presence and validity of verifiable UTR reference.",
                impact="Unverifiable reference confirms not to trust the screenshot.",
                answer_type="yes_no_notsure",
            ),
            _make_q(
                qid="ss_pay_goods",
                text="Is someone pressuring you to release goods, send cash, or provide a service based only on this screenshot?",
                reason="Urgency to release goods before bank settlement is a classic fake-receipt fraud pattern.",
                ev_ids=ev_ids,
                uncertainty="Whether user is being pressured to act before verification.",
                impact="YES warrants holding all goods/services until bank balance updates.",
                answer_type="yes_no",
            ),
        ])

    # 3. Fake KYC / Bank warning screenshot
    elif "kyc" in lower or (
        any(w in lower for w in ("blocked", "suspended", "expires today", "account"))
        and any(w in lower for w in ("update", "verify", "bank"))
    ):
        ev_ids = _find_evidence_ids(ev_map, "kyc_banking", "urgency", "fear_intimidation", "external_link_usage")
        questions.extend([
            _make_q(
                qid="ss_kyc_bank",
                text=(
                    f"This screenshot references {company}. Do you actually hold an account there?"
                    if company
                    else "Which bank or institution does this KYC notification claim to represent?"
                ),
                reason="Identifies whether the warning targets an account you even own.",
                ev_ids=ev_ids,
                uncertainty="Target organization and whether user is a customer.",
                impact="Helps verify inside the correct official banking app.",
                answer_type="yes_no_notsure" if company else "text",
                options=["YES", "NO", "NOT SURE"] if company else [],
            ),
            _make_q(
                qid="ss_kyc_channel",
                text=(
                    f"The screenshot mentions {', '.join(urls + phones) if (urls or phones) else 'an external action'}. Does it show a link, phone number, or QR code for updating KYC?"
                ),
                reason="Real banks do not direct KYC updates through random links, personal phone numbers, or QR codes.",
                ev_ids=ev_ids,
                uncertainty="Presence of external link, phone, or QR redirect.",
                impact="YES confirms phishing mechanism.",
                answer_type="yes_no_notsure",
            ),
            _make_q(
                qid="ss_kyc_creds",
                text="Does it ask you to share an OTP, ATM PIN, or net-banking password?",
                reason="Banks never request PINs, passwords, or OTPs for KYC compliance.",
                ev_ids=ev_ids,
                uncertainty="Credential harvesting request in visual flow.",
                impact="YES confirms high-severity credential phishing.",
                answer_type="yes_no",
            ),
            _make_q(
                qid="ss_kyc_app",
                text=f"Have you seen this same KYC alert inside {company or 'your bank'}'s official mobile application?",
                reason="Checking inside the official app independently resolves whether any KYC action is genuinely due.",
                ev_ids=ev_ids,
                uncertainty="Official in-app confirmation.",
                impact="NO confirms the screenshot alert is fraudulent.",
                answer_type="yes_no_notsure",
            ),
        ])

    # 4. Suspicious Job / Task offer screenshot
    elif any(w in lower for w in ("earn", "daily", "job", "tasks", "part time", "registration fee", "work from home")):
        ev_ids = _find_evidence_ids(ev_map, "financial_pressure", "reward_manipulation")
        questions.extend([
            _make_q(
                qid="ss_job_applied",
                text=f"Did you apply for this job{f' ({amount} offer)' if amount else ''}, or did someone contact you unexpectedly?",
                reason="Unsolicited WhatsApp/Telegram task-job offers promising high daily pay are widespread scams.",
                ev_ids=ev_ids,
                uncertainty="Whether recruitment contact was user-initiated.",
                impact="Unexpected contact points strongly to task-job fraud.",
                answer_type="choice",
                options=["I applied officially", "Contacted unexpectedly", "Not sure"],
            ),
            _make_q(
                qid="ss_job_fee",
                text="Is the recruiter asking for an upfront registration fee, training charge, or security deposit?",
                reason="Legitimate employers do not require applicants to pay registration or task-unlock fees.",
                ev_ids=ev_ids,
                uncertainty="Advance-fee recruitment request.",
                impact="YES confirms job fee scam.",
                answer_type="yes_no_notsure",
            ),
            _make_q(
                qid="ss_job_company",
                text="Does the screenshot identify a verifiable registered company and official corporate website?",
                reason="Task scammers hide behind generic brand names or stolen logos.",
                ev_ids=ev_ids,
                uncertainty="Verifiability of employer.",
                impact="NO advises terminating contact.",
                answer_type="yes_no_notsure",
            ),
            _make_q(
                qid="ss_job_deposit",
                text="Are they asking you to transfer money or complete 'prepaid tasks' that require deposits?",
                reason="Prepaid task scams give small initial payouts to hook victims before locking large deposits.",
                ev_ids=ev_ids,
                uncertainty="Prepaid deposit task mechanism.",
                impact="YES confirms high-risk prepaid task scam.",
                answer_type="yes_no",
            ),
        ])

    # 5. Investment / Money-doubling WhatsApp screenshot
    elif any(w in lower for w in ("double", "guaranteed", "profit", "trading", "crypto", "investment", "returns")):
        ev_ids = _find_evidence_ids(ev_map, "reward_manipulation", "financial_pressure")
        questions.extend([
            _make_q(
                qid="ss_inv_know",
                text="Do you personally know the sender shown in this screenshot?",
                reason="Many investment scams originate from compromised accounts or unknown WhatsApp/Telegram groups.",
                ev_ids=ev_ids,
                uncertainty="Sender relationship and potential account compromise.",
                impact="Unknown sender increases risk; even known contacts can be hacked.",
                answer_type="yes_no",
            ),
            _make_q(
                qid="ss_inv_return",
                text="Is the sender promising guaranteed profits, doubled money, or unusually high returns?",
                reason="No legitimate regulated investment guarantees risk-free or doubled returns.",
                ev_ids=ev_ids,
                uncertainty="Presence of impossible return guarantees.",
                impact="YES confirms investment scam pattern.",
                answer_type="yes_no",
            ),
            _make_q(
                qid="ss_inv_upi",
                text="Are they asking you to transfer money to a personal bank account or personal UPI ID?",
                reason="Regulated brokers/funds do not collect investments via personal UPI handles.",
                ev_ids=ev_ids,
                uncertainty="Personal account payment diversion.",
                impact="YES confirms fraud risk.",
                answer_type="yes_no_notsure",
            ),
            _make_q(
                qid="ss_inv_reg",
                text="Have they provided independently verifiable SEBI/regulatory registration or official company details?",
                reason="Verifying regulatory registration independently protects against fake trading dashboards.",
                ev_ids=ev_ids,
                uncertainty="Regulatory legitimacy.",
                impact="NO confirms not to invest.",
                answer_type="yes_no_notsure",
            ),
        ])

    # 6. OTP screenshot
    elif "otp" in lower or "verification code" in lower:
        ev_ids = _find_evidence_ids(ev_map, "otp_targeting", "impersonation")
        questions.extend([
            _make_q(
                qid="otp_q1",
                text=f"Did you recently request this verification code{f' for {company}' if company else ''} yourself?",
                reason="Determines whether the screenshot captures a normal user-requested login or an unexpected OTP.",
                ev_ids=ev_ids,
                uncertainty="User initiation of OTP.",
                impact="NO flags Unexpected OTP security alert.",
                answer_type="yes_no_notsure",
            ),
            _make_q(
                qid="otp_q3",
                text="Did someone ask you to send them this screenshot or read out the code?",
                reason="Never share OTP screenshots — scammers often ask victims to forward a screenshot under a support pretext.",
                ev_ids=ev_ids,
                uncertainty="Whether third party requested the OTP screenshot.",
                impact="YES confirms OTP theft attempt.",
                answer_type="yes_no",
            ),
        ])

    # 7. Screenshot with URL(s)
    elif urls:
        ev_ids = _find_evidence_ids(ev_map, "external_link_usage")
        questions.extend([
            _make_q(
                qid="ss_url_app",
                text=f"Which app displayed the link '{urls[0]}' shown in this screenshot?",
                reason="Identifies the delivery channel of the extracted URL.",
                ev_ids=ev_ids,
                uncertainty="App source of the visible URL.",
                impact="Clarifies origin context.",
                answer_type="choice",
                options=["SMS App", "WhatsApp / Telegram", "Email", "Browser"],
            ),
            _make_q(
                qid="ss_url_action",
                text=f"Have you already opened '{urls[0]}' or entered any details there?",
                reason="Determines whether containment steps are required.",
                ev_ids=ev_ids,
                uncertainty="Whether user interacted with extracted URL.",
                impact="YES triggers link containment steps.",
                answer_type="yes_no",
            ),
        ])

    # 8. Benign screenshot with no suspicious indicators -> do NOT force unnecessary questions
    elif int(report.get("risk_score", 0)) < 35 and not report.get("evidence"):
        return []

    return [q for q in questions if q.id not in existing_answers][:4]
