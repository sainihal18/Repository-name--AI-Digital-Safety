"""Tests for multilingual (English, Hindi, Hinglish, Telugu, Tenglish) SMS & multi-URL analysis."""
from __future__ import annotations

from fastapi.testclient import TestClient

from backend.main import app

client = TestClient(app)


def test_hindi_legitimate_otp_is_not_flagged_scam():
    res = client.post(
        "/api/v1/scans/sms",
        json={
            "message": "आपका SBI लॉगिन ओटीपी 482910 है। यह 5 मिनट के लिए मान्य है। इसे किसी के साथ साझा न करें।",
            "sender": "SBIBNK",
        },
        headers={"X-Session-Token": "sess_ml_hi"},
    )
    assert res.status_code == 200
    data = res.json()
    assert "Hindi" in data["evidence_bundle"]["detected_language"]
    assert data["original_report"]["verdict"] == "LOW RISK"
    assert len(data["questions"]) >= 1

    ans = client.post(
        f"/api/v1/scans/{data['scan_id']}/agent/answer",
        json={"answers": {data["questions"][0]["id"]: "YES"}},
        headers={"X-Session-Token": "sess_ml_hi"},
    )
    assert ans.status_code == 200
    assert ans.json()["updated_report"]["verdict"] == "LOW RISK"


def test_telugu_legitimate_otp_is_not_flagged_scam():
    res = client.post(
        "/api/v1/scans/sms",
        json={
            "message": "మీ HDFC బ్యాంక్ లాగిన్ ఓటీపీ 739204. ఇది 5 నిమిషాల వరకు చెల్లుతుంది. దీనిని ఎవరితోనూ షేర్ చేయవద్దు.",
            "sender": "HDFCBK",
        },
        headers={"X-Session-Token": "sess_ml_te"},
    )
    assert res.status_code == 200
    data = res.json()
    assert "Telugu" in data["evidence_bundle"]["detected_language"]
    assert data["original_report"]["verdict"] == "LOW RISK"


def test_hinglish_kyc_block_scam_detected():
    res = client.post(
        "/api/v1/scans/sms",
        json={
            "message": "Aapka SBI khata aaj band ho jayega! Turant KYC update karein: http://sbi-kyc-alert.xyz",
            "sender": "+919876543210",
        },
        headers={"X-Session-Token": "sess_ml_hinglish"},
    )
    assert res.status_code == 200
    data = res.json()
    assert "Hinglish" in data["evidence_bundle"]["detected_language"]
    assert data["original_report"]["verdict"] in ("HIGH RISK", "CRITICAL")


def test_tenglish_account_block_otp_scam_detected():
    res = client.post(
        "/api/v1/scans/sms",
        json={
            "message": "Mee account block avutundi, ventane kyc cheyandi mariyu otp cheppandi: http://bank-verify-te.top",
            "sender": "+919876500001",
        },
        headers={"X-Session-Token": "sess_ml_tenglish"},
    )
    assert res.status_code == 200
    data = res.json()
    assert "Tenglish" in data["evidence_bundle"]["detected_language"]
    assert data["original_report"]["verdict"] in ("HIGH RISK", "CRITICAL")


def test_hindi_and_telugu_digital_arrest_scams_flagged_high_or_critical():
    hi = client.post(
        "/api/v1/scans/sms",
        json={
            "message": "सीबीआई अधिकारी बोल रहा हूं। आपके नाम पर मनी लॉन्ड्रिंग का केस है, आप डिजिटल अरेस्ट में हैं। वीडियो कॉल पर रहें और किसी को न बताएं।"
        },
        headers={"X-Session-Token": "sess_ml_da"},
    )
    assert hi.status_code == 200
    hi_data = hi.json()
    assert hi_data["evidence_bundle"]["sms_class"] == "DIGITAL_ARREST_SCAM"
    assert hi_data["original_report"]["verdict"] in ("HIGH RISK", "CRITICAL")
    assert "1930" in hi_data["initial_copilot_message"]["reply"]

    te = client.post(
        "/api/v1/scans/sms",
        json={
            "message": "మీ పేరు మీద డ్రగ్స్ కేసు నమోదైంది. మీరు డిజిటల్ అరెస్ట్‌లో ఉన్నారు. వీడియో కాల్‌లో ఉండండి, ఎవరికీ చెప్పకండి."
        },
        headers={"X-Session-Token": "sess_ml_da"},
    )
    assert te.status_code == 200
    te_data = te.json()
    assert te_data["evidence_bundle"]["sms_class"] == "DIGITAL_ARREST_SCAM"
    assert te_data["original_report"]["verdict"] in ("HIGH RISK", "CRITICAL")


def test_fake_echallan_mparivahan_apk_dropper_malware():
    res = client.post(
        "/api/v1/scans/sms",
        json={
            "message": "Traffic Police Notice: Pending e-challan of Rs 2000. Download & install MParivahan.apk from http://rto-challan-pay.xyz/MParivahan.apk",
            "sender": "+917766554433",
        },
        headers={"X-Session-Token": "sess_ml_apk"},
    )
    assert res.status_code == 200
    data = res.json()
    assert data["evidence_bundle"]["sms_class"] == "APK_MALWARE_SCAM"
    assert data["original_report"]["verdict"] in ("HIGH RISK", "CRITICAL")
    assert any(".apk" in q["text"].lower() for q in data["questions"])


def test_electricity_disconnection_tonight_extracts_coin_domain():
    res = client.post(
        "/api/v1/scans/sms",
        json={
            "message": "Dear Customer, Your electricity bill is due, Your power supply will be cut off tonight if you do not pay now: bill-update.co.in",
            "sender": "+919820112233",
        },
        headers={"X-Session-Token": "sess_ml_elec"},
    )
    assert res.status_code == 200
    data = res.json()
    assert data["evidence_bundle"]["sms_class"] == "UTILITY_DISCONNECTION_SCAM"
    assert "bill-update.co.in" in data["original_report"]["extracted_urls"]
    assert data["original_report"]["verdict"] in ("SUSPICIOUS", "HIGH RISK", "CRITICAL")
    assert any("electricity" in q["text"].lower() for q in data["questions"])


def test_dialer_401_and_anydesk_remote_access_trap():
    res = client.post(
        "/api/v1/scans/sms",
        json={
            "message": "Your KYC is pending, dial *401#9876543210 and download AnyDesk to share your screen immediately."
        },
        headers={"X-Session-Token": "sess_ml_remote"},
    )
    assert res.status_code == 200
    data = res.json()
    assert data["evidence_bundle"]["sms_class"] == "REMOTE_ACCESS_TRAP"
    assert data["original_report"]["verdict"] in ("HIGH RISK", "CRITICAL")
    assert any("*401#" in q["text"] or "anydesk" in q["text"].lower() for q in data["questions"])


def test_upi_refund_pin_trap():
    res = client.post(
        "/api/v1/scans/sms",
        json={
            "message": "Income tax refund of Rs 14,500 approved! Approve UPI collect request and enter UPI PIN to receive money."
        },
        headers={"X-Session-Token": "sess_ml_upi"},
    )
    assert res.status_code == 200
    data = res.json()
    assert data["evidence_bundle"]["sms_class"] == "UPI_PAYMENT"
    assert any("upi pin" in q["text"].lower() or "collect request" in q["text"].lower() for q in data["questions"])


def test_multi_url_sms_inspects_second_malicious_url_too():
    res = client.post(
        "/api/v1/scans/sms",
        json={
            "message": "Info at https://www.google.com or verify account immediately at http://192.168.1.99/sbi/login.php"
        },
        headers={"X-Session-Token": "sess_ml_multiurl"},
    )
    assert res.status_code == 200
    data = res.json()
    urls = data["original_report"]["extracted_urls"]
    assert len(urls) == 2
    assert data["original_report"]["verdict"] in ("HIGH RISK", "CRITICAL")
    ev_types = {e["type"] for e in data["original_report"]["evidence"]}
    assert "ip_address_host" in ev_types
