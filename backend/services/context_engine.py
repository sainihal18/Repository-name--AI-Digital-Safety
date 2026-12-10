"""Advanced AI Context Question Engine."""
from __future__ import annotations

from typing import Any, Dict, List

from backend.analyzers.sms_classifier import SMSClass


def generate_context_questions(
    sms_class: SMSClass, entities: Dict[str, Any], raw_message: str = ""
) -> List[Dict[str, str]]:
    """Generate dynamic, NLP-driven investigation questions (max 4)."""
    questions: List[Dict[str, str]] = []

    company = entities.get("company_name") or "this service"
    amount = entities.get("amount") or "the specified amount"
    otp_code = entities.get("otp_code")
    account = entities.get("account_last_digits")
    time_val = entities.get("time_validity")
    urls = entities.get("urls", [])

    msg_lower = raw_message.lower()

    if sms_class == SMSClass.OTP_AUTHENTICATION:
        if company != "this service":
            questions.append({
                "id": "otp_q1",
                "text": f"Did you just open the {company} app or website and enter your phone number?",
                "type": "YES_NO_NOTSURE",
            })
        else:
            questions.append({
                "id": "otp_q1",
                "text": "Did you explicitly request a verification code just now?",
                "type": "YES_NO_NOTSURE",
            })

        if otp_code:
            questions.append({
                "id": "otp_q2",
                "text": f"Are you currently trying to enter the code '{otp_code}' yourself?",
                "type": "YES_NO",
            })
        elif time_val:
            questions.append({
                "id": "otp_q_time",
                "text": f"Did this OTP arrive within {time_val} of your request?",
                "type": "YES_NO",
            })
        else:
            questions.append({
                "id": "otp_q2",
                "text": "Did this message arrive immediately after you requested it?",
                "type": "YES_NO",
            })

        if "call" in msg_lower or "share" in msg_lower:
            questions.append({
                "id": "otp_q3",
                "text": "Is anyone on a phone call or chat asking you to share this code?",
                "type": "YES_NO",
            })

        if urls:
            questions.append({
                "id": "otp_q4",
                "text": f"This message contains a link ({urls[0]}). Were you expecting a link instead of an in-app code?",
                "type": "YES_NO",
            })

    elif sms_class in (SMSClass.BANK_ALERT_LEGITIMATE, SMSClass.BANK_TRANSACTION):
        if amount and amount != "the specified amount":
            if "debited" in msg_lower or "deducted" in msg_lower:
                questions.append({
                    "id": "bank_q1",
                    "text": f"Did you authorize a payment of {amount} just now?",
                    "type": "YES_NO_NOTSURE",
                })
            else:
                questions.append({
                    "id": "bank_q1",
                    "text": f"Were you expecting to receive {amount}?",
                    "type": "YES_NO_NOTSURE",
                })
        else:
            questions.append({
                "id": "bank_q1",
                "text": "Did you make a bank transaction in the last 5 minutes?",
                "type": "YES_NO_NOTSURE",
            })

        if account:
            questions.append({
                "id": "bank_q_acct",
                "text": f"Does the account ending in {account} belong to you?",
                "type": "YES_NO",
            })

        if urls or "call" in msg_lower:
            questions.append({
                "id": "bank_q2",
                "text": "Does the message ask you to click a link or call an unfamiliar phone number?",
                "type": "YES_NO",
            })

    elif sms_class == SMSClass.KYC_SCAM:
        if company != "this service":
            questions.append({
                "id": "kyc_q1",
                "text": f"Did {company} show this same KYC notice inside their official app?",
                "type": "YES_NO",
            })
        else:
            questions.append({
                "id": "kyc_q1",
                "text": "Did your bank notify you about KYC inside their official app?",
                "type": "YES_NO",
            })
        if urls:
            questions.append({
                "id": "kyc_q2",
                "text": f"Did you already click the link ({urls[0]}) or enter any details?",
                "type": "YES_NO",
            })
        questions.append({
            "id": "channel_q1",
            "text": "Did this arrive unexpectedly from a personal mobile number or forwarded chat?",
            "type": "YES_NO_NOTSURE",
        })

    elif sms_class == SMSClass.DELIVERY_UPDATE:
        questions.append({
            "id": "delivery_q1",
            "text": "Are you actively expecting a package delivery today?",
            "type": "YES_NO",
        })
        questions.append({
            "id": "delivery_q2",
            "text": "Does the message ask for an address fee, custom duty, or OTP to release the parcel?",
            "type": "YES_NO",
        })

    elif sms_class == SMSClass.PRIZE_LOTTERY_SCAM:
        questions.append({
            "id": "prize_q1",
            "text": "Did you officially enter a verified contest or lucky draw recently?",
            "type": "YES_NO",
        })
        if urls:
            questions.append({
                "id": "prize_q2",
                "text": "Have you already clicked the claim link or shared bank/UPI details?",
                "type": "YES_NO",
            })

    elif sms_class in (SMSClass.UPI_PAYMENT, SMSClass.LOAN_SCAM, SMSClass.JOB_SCAM):
        questions.append({
            "id": "gen_q1",
            "text": "Did you initiate this request or apply on an official, verified platform?",
            "type": "YES_NO_NOTSURE",
        })
        questions.append({
            "id": "action_q1",
            "text": "Is the sender asking you to pay a fee, approve a UPI collect request, or enter your PIN?",
            "type": "YES_NO",
        })

    elif sms_class == SMSClass.PHISHING_LINK_SMS:
        if urls:
            questions.append({
                "id": "phish_q1",
                "text": f"Were you expecting to receive the link '{urls[0]}' from {company}?",
                "type": "YES_NO_NOTSURE",
            })
        questions.append({
            "id": "action_clicked",
            "text": "Have you already clicked the link or submitted credentials on that page?",
            "type": "YES_NO",
        })

    # Fallback for any other non-immediate-critical class
    if not questions and sms_class not in (SMSClass.DIGITAL_ARREST_SCAM, SMSClass.INVESTMENT_SCAM):
        questions.append({
            "id": "gen_q1",
            "text": "Were you expecting to receive this specific message today?",
            "type": "YES_NO_NOTSURE",
        })
        if urls:
            questions.append({
                "id": "gen_q2",
                "text": "Do you recognize and trust the website domain included in this message?",
                "type": "YES_NO",
            })

    return questions[:4]
