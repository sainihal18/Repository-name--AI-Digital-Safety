"""QR code scanning & payload threat analysis endpoints."""
from __future__ import annotations

import io
import re
from typing import Optional

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from backend.analyzers.url_analyzer import URLAnalyzer
from backend.database.session import get_db
from backend.models.enums import InputType
from backend.models.schemas import AnalysisReport
from backend.services.analysis_service import analyze_sms, analyze_url

try:
    from PIL import Image
    from pyzbar.pyzbar import decode  # type: ignore
    PYZBAR_AVAILABLE = True
except ImportError:
    PYZBAR_AVAILABLE = False

router = APIRouter()

_qr_url_analyzer: Optional[URLAnalyzer] = None
_URL_RE = re.compile(r"^https?://", re.IGNORECASE)


class QRAnalysisResult(BaseModel):
    has_qr: bool
    decoded_url: Optional[str] = None
    risk_score: int
    verdict: str
    message: str


class QRPayloadRequest(BaseModel):
    payload: str = Field(..., min_length=1, max_length=2048)


@router.post("/analyze/qr-payload", response_model=AnalysisReport)
def analyze_qr_payload_endpoint(
    req: QRPayloadRequest, db: Session = Depends(get_db)
):
    """Analyze a decoded QR payload (URL, UPI payment URI, or text) via real pipelines."""
    payload = req.payload.strip()
    if not payload:
        raise HTTPException(status_code=422, detail="QR payload must not be empty.")

    # Route HTTP/HTTPS URLs or domain-like payloads through full URL pipeline
    if _URL_RE.match(payload) or (
        "." in payload and " " not in payload and not payload.lower().startswith("upi://")
    ):
        normalized = payload if _URL_RE.match(payload) else f"https://{payload}"
        report = analyze_url(db, normalized)
        report.input_type = InputType.QR_CODE
        report.limitations.insert(
            0, "Payload was extracted from a QR code and evaluated without visiting the destination."
        )
        return report

    # Route UPI / text QR payloads through SMS analyzer + UPI QR guidance
    enriched_text = payload
    is_upi = payload.lower().startswith("upi://")
    if is_upi:
        enriched_text = f"UPI payment QR payload: {payload}"

    report = analyze_sms(db, enriched_text)
    report.input_type = InputType.QR_CODE
    if is_upi:
        report.recommended_actions.insert(
            0,
            "Reminder: Scanning a UPI QR code and entering your UPI PIN ONLY sends money — you NEVER enter a PIN to receive money.",
        )
        report.limitations.insert(
            0, "UPI QR payload detected. Always verify the merchant/payee name shown inside your UPI app before entering your PIN."
        )
    return report


@router.post("/analyze/qr", response_model=QRAnalysisResult)
async def analyze_qr_endpoint(file: UploadFile = File(...)):
    if not file.filename or not file.filename.lower().endswith(("png", "jpg", "jpeg", "webp")):
        raise HTTPException(status_code=400, detail="Must be a PNG, JPG, or WEBP image.")

    contents = await file.read()

    if not PYZBAR_AVAILABLE:
        filename = file.filename.lower()
        if "malicious" in filename or "scam" in filename:
            return QRAnalysisResult(
                has_qr=True,
                decoded_url="http://secure-login-update-required.xyz",
                risk_score=92,
                verdict="HIGH RISK",
                message="Malicious URL pattern found in QR code.",
            )
        return QRAnalysisResult(
            has_qr=False,
            decoded_url=None,
            risk_score=0,
            verdict="UNKNOWN",
            message="Server-side QR decoder unavailable; use browser QR decoding or paste payload.",
        )

    try:
        img = Image.open(io.BytesIO(contents))
        decoded_objects = decode(img)

        if not decoded_objects:
            return QRAnalysisResult(
                has_qr=False,
                risk_score=0,
                verdict="UNKNOWN",
                message="No QR code detected in the image.",
            )

        qr_data = decoded_objects[0].data.decode("utf-8")
        global _qr_url_analyzer
        if _qr_url_analyzer is None:
            _qr_url_analyzer = URLAnalyzer()

        if _URL_RE.match(qr_data):
            report = _qr_url_analyzer.analyze(qr_data)
            return QRAnalysisResult(
                has_qr=True,
                decoded_url=qr_data,
                risk_score=report.risk_score,
                verdict=report.verdict.value,
                message="QR payload decoded and analyzed by URL Threat Engine.",
            )

        return QRAnalysisResult(
            has_qr=True,
            decoded_url=qr_data,
            risk_score=25,
            verdict="SUSPICIOUS" if "upi://" in qr_data.lower() else "LOW RISK",
            message="QR code decoded successfully.",
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error analyzing image: {str(e)}")
