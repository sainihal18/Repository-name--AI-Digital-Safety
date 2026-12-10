"""Tests for Phase 2 AI Cyber Copilot agent and QR payload analysis."""
from fastapi.testclient import TestClient

from backend.main import app

client = TestClient(app)


def test_copilot_analyzes_embedded_kyc_sms_with_flowchart():
    res = client.post(
        "/api/v1/copilot/chat",
        json={
            "message": "Analyze this SMS: URGENT your SBI KYC is pending verify at http://sbi-kyc-update.xyz",
            "history": [],
        },
    )
    assert res.status_code == 200
    data = res.json()
    assert "reply" in data
    assert data["flowchart"] is not None
    assert len(data["flowchart"]["nodes"]) >= 3
    assert len(data["follow_up_questions"]) >= 2
    assert len(data["reasoning_steps"]) >= 2
    assert data["detected_analysis"] is not None


def test_copilot_handles_shared_otp_emergency():
    res = client.post(
        "/api/v1/copilot/chat",
        json={
            "message": "I shared my OTP with a caller, what should I do?",
            "history": [],
        },
    )
    assert res.status_code == 200
    data = res.json()
    assert "1930" in data["reply"]
    assert data["flowchart"] is not None
    assert len(data["suggested_actions"]) >= 2


def test_copilot_explains_pipeline_flowchart():
    res = client.post(
        "/api/v1/copilot/chat",
        json={
            "message": "Show me ScamShield AI investigation pipeline flowchart",
            "history": [],
        },
    )
    assert res.status_code == 200
    data = res.json()
    assert data["flowchart"] is not None
    assert len(data["flowchart"]["nodes"]) == 5


def test_qr_payload_url_analysis():
    res = client.post(
        "/api/v1/analyze/qr-payload",
        json={"payload": "http://sbi-kyc-verify-account-update.xyz/login.php"},
    )
    assert res.status_code == 200
    data = res.json()
    assert data["input_type"] == "QR_CODE"
    assert data["verdict"] in ("HIGH RISK", "CRITICAL")
    assert data["risk_score"] >= 50
    assert len(data["recommended_actions"]) >= 1
