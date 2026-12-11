"""Scan-isolated multi-agent Copilot API endpoints (/api/v1/scans/*)."""
from __future__ import annotations

from datetime import datetime, timezone
import json
import uuid
from typing import Optional

from fastapi import APIRouter, Depends, File, Form, Header, HTTPException, UploadFile
from sqlalchemy.orm import Session

from backend.analyzers.entity_extractor import extract_entities
from backend.analyzers.image_analyzer import analyze_image
from backend.analyzers.multilingual import analyze_multilingual
from backend.analyzers.sms_classifier import classify_message_type
from backend.database import crud, scan_crud
from backend.database.session import get_db
from backend.models.enums import InputType, ScamCategory, Verdict
from backend.models.schemas import AnalysisReport, Explainability, ModelInfo, ScamDNA
from backend.models.scan_schemas import (
    AgentAnswerRequest,
    AgentChatRequest,
    AgentChatResponse,
    AgentHistoryMessage,
    InvestigationState,
    ScanCreateSMSRequest,
    ScanCreateURLRequest,
    ScanInvestigationResponse,
)
from backend.rules.safe_signals import check_safe_signals
from backend.security.validators import ValidationError
from backend.services.agents.specialists import orchestrator
from backend.services.analysis_service import analyze_sms, analyze_url

router = APIRouter()


@router.post("/scans/sms", response_model=ScanInvestigationResponse)
def create_sms_scan_investigation(
    request: ScanCreateSMSRequest,
    db: Session = Depends(get_db),
    x_session_token: Optional[str] = Header(default=None),
):
    """Run SMS detection engine and initialize an isolated SMS AI Copilot investigation."""
    try:
        report = analyze_sms(db, request.message)
    except ValidationError as exc:
        raise HTTPException(status_code=422, detail=str(exc))

    report_dict = report.model_dump(mode="json")
    sms_class = classify_message_type(request.message)
    entities = extract_entities(request.message)
    safe_signals = check_safe_signals(request.message, request.sender or "")
    ml_ctx = analyze_multilingual(request.message)

    evidence_bundle = {
        "sms_class": sms_class.value,
        "entities": entities,
        "safe_signals": safe_signals,
        "detected_language": ml_ctx["detected_language"],
        "multilingual": ml_ctx,
        "sender": request.sender or "",
        "extracted_urls": report.extracted_urls,
        "suspicious_terms": report.suspicious_terms,
    }

    questions = orchestrator.context_agent.generate_questions(
        scan_type="SMS",
        raw_input=request.message,
        report=report_dict,
        evidence_bundle=evidence_bundle,
        existing_answers={},
    )
    initial_state = (
        InvestigationState.QUESTIONS_GENERATED.value
        if questions
        else InvestigationState.FINAL_ASSESSMENT_READY.value
    )

    inv, conv = scan_crud.create_scan_investigation(
        db,
        scan_id=report.analysis_id,
        scan_type="SMS",
        owner_token=x_session_token or "public_demo",
        state=initial_state,
        raw_input=request.message,
        original_report=report_dict,
        evidence_bundle=evidence_bundle,
    )

    initial_msg = orchestrator.orchestrate(
        scan_id=inv.scan_id,
        conversation_id=conv.conversation_id,
        scan_type="SMS",
        raw_input=request.message,
        user_message="Provide initial SMS investigation summary",
        history=[],
        original_report=report_dict,
        updated_report=None,
        evidence_bundle=evidence_bundle,
        context_answers={},
        state=InvestigationState(initial_state),
    )
    scan_crud.append_agent_message(
        db,
        conversation_id=conv.conversation_id,
        scan_id=inv.scan_id,
        role="assistant",
        content=initial_msg.reply,
        structured=initial_msg.model_dump(mode="json"),
    )

    return ScanInvestigationResponse(
        scan_id=inv.scan_id,
        conversation_id=conv.conversation_id,
        scan_type="SMS",
        state=InvestigationState(initial_state),
        sanitized_preview=inv.sanitized_preview,
        original_report=report_dict,
        updated_report=None,
        evidence_bundle=evidence_bundle,
        context_answers={},
        questions=questions,
        suggested_questions=orchestrator.build_suggested_questions("SMS", report_dict, evidence_bundle),
        initial_copilot_message=initial_msg,
        created_at=inv.created_at,
    )


@router.post("/scans/url", response_model=ScanInvestigationResponse)
def create_url_scan_investigation(
    request: ScanCreateURLRequest,
    db: Session = Depends(get_db),
    x_session_token: Optional[str] = Header(default=None),
):
    """Run URL detection engine and initialize an isolated URL AI Copilot investigation."""
    try:
        report = analyze_url(db, request.url)
    except ValidationError as exc:
        raise HTTPException(status_code=422, detail=str(exc))

    report_dict = report.model_dump(mode="json")
    from urllib.parse import urlparse

    parsed = urlparse(request.url if "://" in request.url else f"http://{request.url}")
    evidence_bundle = {
        "domain": parsed.hostname or request.url,
        "protocol": parsed.scheme or "http",
        "extracted_urls": report.extracted_urls or [request.url],
        "suspicious_terms": report.suspicious_terms,
        "threat_intelligence": report_dict.get("threat_intelligence") or [],
    }

    questions = orchestrator.context_agent.generate_questions(
        scan_type="URL",
        raw_input=request.url,
        report=report_dict,
        evidence_bundle=evidence_bundle,
        existing_answers={},
    )
    initial_state = (
        InvestigationState.QUESTIONS_GENERATED.value
        if questions
        else InvestigationState.FINAL_ASSESSMENT_READY.value
    )

    inv, conv = scan_crud.create_scan_investigation(
        db,
        scan_id=report.analysis_id,
        scan_type="URL",
        owner_token=x_session_token or "public_demo",
        state=initial_state,
        raw_input=request.url,
        original_report=report_dict,
        evidence_bundle=evidence_bundle,
    )

    initial_msg = orchestrator.orchestrate(
        scan_id=inv.scan_id,
        conversation_id=conv.conversation_id,
        scan_type="URL",
        raw_input=request.url,
        user_message="Provide initial URL investigation summary",
        history=[],
        original_report=report_dict,
        updated_report=None,
        evidence_bundle=evidence_bundle,
        context_answers={},
        state=InvestigationState(initial_state),
    )
    scan_crud.append_agent_message(
        db,
        conversation_id=conv.conversation_id,
        scan_id=inv.scan_id,
        role="assistant",
        content=initial_msg.reply,
        structured=initial_msg.model_dump(mode="json"),
    )

    return ScanInvestigationResponse(
        scan_id=inv.scan_id,
        conversation_id=conv.conversation_id,
        scan_type="URL",
        state=InvestigationState(initial_state),
        sanitized_preview=inv.sanitized_preview,
        original_report=report_dict,
        updated_report=None,
        evidence_bundle=evidence_bundle,
        context_answers={},
        questions=questions,
        suggested_questions=orchestrator.build_suggested_questions("URL", report_dict, evidence_bundle),
        initial_copilot_message=initial_msg,
        created_at=inv.created_at,
    )


@router.post("/scans/screenshot", response_model=ScanInvestigationResponse)
async def create_screenshot_scan_investigation(
    file: Optional[UploadFile] = File(default=None),
    ocr_text: Optional[str] = Form(default=None),
    ocr_confidence: Optional[float] = Form(default=None),
    db: Session = Depends(get_db),
    x_session_token: Optional[str] = Header(default=None),
):
    """Run Screenshot OCR/analysis and initialize an isolated Screenshot AI Copilot."""
    clean_ocr = (ocr_text or "").strip()

    if clean_ocr and len(clean_ocr) >= 5:
        try:
            report = analyze_sms(db, clean_ocr[:2000])
        except ValidationError as exc:
            raise HTTPException(status_code=422, detail=str(exc))
        report.input_type = InputType.SCREENSHOT
        report.analysis_id = f"img_{uuid.uuid4().hex[:12]}"
        if ocr_confidence is not None and ocr_confidence < 75:
            report.limitations.append(
                f"OCR text confidence was {ocr_confidence:.0f}%; visually double-check amounts, phone numbers, and URLs."
            )
        crud.save_analysis(db, report, raw_content=clean_ocr[:2000])
        raw_input = clean_ocr
    elif clean_ocr:
        report = AnalysisReport(
            analysis_id=f"img_{uuid.uuid4().hex[:12]}",
            timestamp=datetime.now(timezone.utc),
            input_type=InputType.SCREENSHOT,
            verdict=Verdict.UNKNOWN,
            risk_score=0,
            confidence=15,
            category=ScamCategory.GENERAL_SPAM,
            evidence=[],
            scam_dna=ScamDNA(),
            recommended_actions=[
                "The extracted screenshot text is too short or unclear to verify.",
                "Upload a clearer screenshot or paste the full visible text.",
            ],
            explainability=Explainability(
                flagged_reasons=[],
                rule_score=0,
                ml_score=0,
                fusion_method="ocr_insufficient",
            ),
            model=ModelInfo(name="screenshot-ocr-check", loaded=True, version="v1", type="heuristic"),
            feature_version="ocr-1.0",
            risk_engine_version="phase3-v1",
            limitations=[
                "OCR text was too short or low-quality (<5 characters) to inspect reliably."
            ],
            reason="Insufficient readable OCR text extracted from screenshot.",
        )
        crud.save_analysis(db, report, raw_content=clean_ocr[:2000])
        raw_input = clean_ocr
    elif file is not None:
        if not (file.content_type or "").startswith("image/"):
            raise HTTPException(status_code=400, detail="File must be an image.")
        contents = await file.read()
        if not contents:
            raise HTTPException(status_code=400, detail="Empty image uploaded.")
        report = await analyze_image(contents, file.filename or "screenshot.png")
        crud.save_analysis(db, report, raw_content=file.filename or "screenshot.png")
        raw_input = f"[Screenshot: {file.filename}]"
    else:
        raise HTTPException(status_code=422, detail="Provide either a screenshot file or OCR text.")

    report_dict = report.model_dump(mode="json")
    entities = extract_entities(raw_input) if clean_ocr else {}
    ml_ctx = analyze_multilingual(clean_ocr) if clean_ocr else {"detected_language": "Unknown"}
    evidence_bundle = {
        "ocr_text": clean_ocr[:1200] if clean_ocr else "",
        "ocr_confidence": ocr_confidence,
        "detected_language": ml_ctx["detected_language"],
        "entities": entities,
        "extracted_urls": report.extracted_urls,
        "suspicious_terms": report.suspicious_terms,
    }

    questions = orchestrator.context_agent.generate_questions(
        scan_type="SCREENSHOT",
        raw_input=raw_input,
        report=report_dict,
        evidence_bundle=evidence_bundle,
        existing_answers={},
        ocr_confidence=ocr_confidence,
    )
    initial_state = (
        InvestigationState.QUESTIONS_GENERATED.value
        if questions
        else InvestigationState.FINAL_ASSESSMENT_READY.value
    )

    inv, conv = scan_crud.create_scan_investigation(
        db,
        scan_id=report.analysis_id,
        scan_type="SCREENSHOT",
        owner_token=x_session_token or "public_demo",
        state=initial_state,
        raw_input=raw_input,
        original_report=report_dict,
        evidence_bundle=evidence_bundle,
        ocr_confidence=ocr_confidence,
    )

    initial_msg = orchestrator.orchestrate(
        scan_id=inv.scan_id,
        conversation_id=conv.conversation_id,
        scan_type="SCREENSHOT",
        raw_input=raw_input,
        user_message="Provide initial screenshot investigation summary",
        history=[],
        original_report=report_dict,
        updated_report=None,
        evidence_bundle=evidence_bundle,
        context_answers={},
        state=InvestigationState(initial_state),
        ocr_confidence=ocr_confidence,
    )
    scan_crud.append_agent_message(
        db,
        conversation_id=conv.conversation_id,
        scan_id=inv.scan_id,
        role="assistant",
        content=initial_msg.reply,
        structured=initial_msg.model_dump(mode="json"),
    )

    return ScanInvestigationResponse(
        scan_id=inv.scan_id,
        conversation_id=conv.conversation_id,
        scan_type="SCREENSHOT",
        state=InvestigationState(initial_state),
        sanitized_preview=inv.sanitized_preview,
        ocr_confidence=ocr_confidence,
        original_report=report_dict,
        updated_report=None,
        evidence_bundle=evidence_bundle,
        context_answers={},
        questions=questions,
        suggested_questions=orchestrator.build_suggested_questions("SCREENSHOT", report_dict, evidence_bundle),
        initial_copilot_message=initial_msg,
        created_at=inv.created_at,
    )


@router.get("/scans/{scan_id}", response_model=ScanInvestigationResponse)
def get_scan_investigation_endpoint(
    scan_id: str,
    db: Session = Depends(get_db),
    x_session_token: Optional[str] = Header(default=None),
):
    inv, conv = scan_crud.get_authorized_scan(db, scan_id, x_session_token)
    original_report = json.loads(inv.original_report_json)
    updated_report = json.loads(inv.updated_report_json) if inv.updated_report_json else None
    evidence_bundle = json.loads(inv.evidence_json)
    answers = json.loads(inv.context_answers_json)

    questions = orchestrator.context_agent.generate_questions(
        scan_type=inv.scan_type,
        raw_input=inv.sanitized_preview,
        report=updated_report or original_report,
        evidence_bundle=evidence_bundle,
        existing_answers=answers,
        ocr_confidence=inv.ocr_confidence,
    )

    return ScanInvestigationResponse(
        scan_id=inv.scan_id,
        conversation_id=conv.conversation_id,
        scan_type=inv.scan_type,
        state=InvestigationState(inv.state),
        sanitized_preview=inv.sanitized_preview,
        ocr_confidence=inv.ocr_confidence,
        original_report=original_report,
        updated_report=updated_report,
        evidence_bundle=evidence_bundle,
        context_answers=answers,
        questions=questions,
        suggested_questions=orchestrator.build_suggested_questions(
            inv.scan_type, updated_report or original_report, evidence_bundle
        ),
        initial_copilot_message=None,
        created_at=inv.created_at,
    )


@router.get("/scans/{scan_id}/evidence")
def get_scan_evidence_endpoint(
    scan_id: str,
    db: Session = Depends(get_db),
    x_session_token: Optional[str] = Header(default=None),
):
    inv, _ = scan_crud.get_authorized_scan(db, scan_id, x_session_token)
    original_report = json.loads(inv.original_report_json)
    updated_report = json.loads(inv.updated_report_json) if inv.updated_report_json else None
    evidence_bundle = json.loads(inv.evidence_json)
    return {
        "scan_id": inv.scan_id,
        "scan_type": inv.scan_type,
        "state": inv.state,
        "original_verdict": original_report.get("verdict"),
        "original_risk_score": original_report.get("risk_score"),
        "updated_verdict": updated_report.get("verdict") if updated_report else None,
        "updated_risk_score": updated_report.get("risk_score") if updated_report else None,
        "evidence": (updated_report or original_report).get("evidence", []),
        "evidence_bundle": evidence_bundle,
    }


@router.post("/scans/{scan_id}/agent/answer", response_model=ScanInvestigationResponse)
def submit_agent_context_answers(
    scan_id: str,
    request: AgentAnswerRequest,
    db: Session = Depends(get_db),
    x_session_token: Optional[str] = Header(default=None),
):
    """Attach user context answers, re-evaluate through risk engine, and run specialists."""
    inv, conv = scan_crud.get_authorized_scan(db, scan_id, x_session_token)
    original_report = json.loads(inv.original_report_json)
    evidence_bundle = json.loads(inv.evidence_json)
    merged_answers = json.loads(inv.context_answers_json)
    merged_answers.update(request.answers)

    updated_report, _, _ = orchestrator.context_agent.reevaluate_with_answers(
        scan_type=inv.scan_type,
        raw_input=inv.sanitized_preview,
        original_report=original_report,
        evidence_bundle=evidence_bundle,
        answers=merged_answers,
    )

    remaining_questions = orchestrator.context_agent.generate_questions(
        scan_type=inv.scan_type,
        raw_input=inv.sanitized_preview,
        report=updated_report,
        evidence_bundle=evidence_bundle,
        existing_answers=merged_answers,
        ocr_confidence=inv.ocr_confidence,
    )
    lowered_answers = " ".join(str(v).lower() for v in merged_answers.values())
    user_compromised = any(
        phrase in lowered_answers
        for phrase in ("entered", "shared otp", "shared pin", "paid", "transferred", "sent money")
    )
    new_state = (
        InvestigationState.FINAL_ASSESSMENT_READY.value
        if (not remaining_questions or user_compromised)
        else InvestigationState.WAITING_FOR_USER_ANSWER.value
    )
    inv = scan_crud.update_scan_context_and_report(
        db,
        inv,
        state=new_state,
        context_answers=merged_answers,
        updated_report=updated_report,
    )

    # Sync updated verdict/score back to Analysis history row if stored
    analysis_row = crud.get_analysis(db, inv.scan_id)
    if analysis_row is not None:
        analysis_row.verdict = str(updated_report.get("verdict", analysis_row.verdict))
        analysis_row.risk_score = int(updated_report.get("risk_score", analysis_row.risk_score))
        analysis_row.report_json = json.dumps(updated_report, default=str)
        db.add(analysis_row)
        db.commit()

    history = scan_crud.get_conversation_messages(db, conv.conversation_id)
    summary_text = ", ".join(f"{k}={v}" for k, v in request.answers.items())
    scan_crud.append_agent_message(
        db,
        conversation_id=conv.conversation_id,
        scan_id=inv.scan_id,
        role="user",
        content=f"Context provided: {summary_text}",
    )

    ai_resp = orchestrator.orchestrate(
        scan_id=inv.scan_id,
        conversation_id=conv.conversation_id,
        scan_type=inv.scan_type,
        raw_input=inv.sanitized_preview,
        user_message=f"Re-evaluate with my context answers: {summary_text}",
        history=history,
        original_report=original_report,
        updated_report=updated_report,
        evidence_bundle=evidence_bundle,
        context_answers=merged_answers,
        state=InvestigationState(new_state),
        ocr_confidence=inv.ocr_confidence,
    )
    scan_crud.append_agent_message(
        db,
        conversation_id=conv.conversation_id,
        scan_id=inv.scan_id,
        role="assistant",
        content=ai_resp.reply,
        structured=ai_resp.model_dump(mode="json"),
    )

    return ScanInvestigationResponse(
        scan_id=inv.scan_id,
        conversation_id=conv.conversation_id,
        scan_type=inv.scan_type,
        state=InvestigationState(new_state),
        sanitized_preview=inv.sanitized_preview,
        ocr_confidence=inv.ocr_confidence,
        original_report=original_report,
        updated_report=updated_report,
        evidence_bundle=evidence_bundle,
        context_answers=merged_answers,
        questions=ai_resp.follow_up_questions,
        suggested_questions=ai_resp.suggested_questions,
        initial_copilot_message=ai_resp,
        created_at=inv.created_at,
    )


@router.post("/scans/{scan_id}/agent/chat", response_model=AgentChatResponse)
def agent_chat_endpoint(
    scan_id: str,
    request: AgentChatRequest,
    db: Session = Depends(get_db),
    x_session_token: Optional[str] = Header(default=None),
):
    """Chat with the scan-isolated Copilot (SMS, URL, or Screenshot)."""
    inv, conv = scan_crud.get_authorized_scan(db, scan_id, x_session_token)
    original_report = json.loads(inv.original_report_json)
    updated_report = json.loads(inv.updated_report_json) if inv.updated_report_json else None
    evidence_bundle = json.loads(inv.evidence_json)
    answers = json.loads(inv.context_answers_json)

    history = scan_crud.get_conversation_messages(db, conv.conversation_id)
    scan_crud.append_agent_message(
        db,
        conversation_id=conv.conversation_id,
        scan_id=inv.scan_id,
        role="user",
        content=request.message,
    )

    next_state = InvestigationState.FOLLOW_UP_CHAT
    ai_resp = orchestrator.orchestrate(
        scan_id=inv.scan_id,
        conversation_id=conv.conversation_id,
        scan_type=inv.scan_type,
        raw_input=inv.sanitized_preview,
        user_message=request.message,
        history=history,
        original_report=original_report,
        updated_report=updated_report,
        evidence_bundle=evidence_bundle,
        context_answers=answers,
        state=next_state,
        ocr_confidence=inv.ocr_confidence,
    )
    scan_crud.update_scan_context_and_report(
        db,
        inv,
        state=next_state.value,
        context_answers=answers,
    )
    scan_crud.append_agent_message(
        db,
        conversation_id=conv.conversation_id,
        scan_id=inv.scan_id,
        role="assistant",
        content=ai_resp.reply,
        structured=ai_resp.model_dump(mode="json"),
    )
    return ai_resp


@router.get("/scans/{scan_id}/agent/history", response_model=list[AgentHistoryMessage])
def get_agent_history_endpoint(
    scan_id: str,
    db: Session = Depends(get_db),
    x_session_token: Optional[str] = Header(default=None),
):
    _, conv = scan_crud.get_authorized_scan(db, scan_id, x_session_token)
    return scan_crud.get_conversation_messages(db, conv.conversation_id)


@router.post("/scans/{scan_id}/agent/reset")
def reset_agent_conversation_endpoint(
    scan_id: str,
    db: Session = Depends(get_db),
    x_session_token: Optional[str] = Header(default=None),
):
    inv, conv = scan_crud.get_authorized_scan(db, scan_id, x_session_token)
    new_conv = scan_crud.reset_conversation_messages(db, inv, conv)
    return {"scan_id": inv.scan_id, "conversation_id": new_conv.conversation_id, "reset": True}


@router.get("/scans/{scan_id}/agent/suggestions")
def get_agent_suggestions_endpoint(
    scan_id: str,
    db: Session = Depends(get_db),
    x_session_token: Optional[str] = Header(default=None),
):
    inv, _ = scan_crud.get_authorized_scan(db, scan_id, x_session_token)
    active = json.loads(inv.updated_report_json or inv.original_report_json)
    bundle = json.loads(inv.evidence_json)
    return {
        "scan_id": inv.scan_id,
        "scan_type": inv.scan_type,
        "suggested_questions": orchestrator.build_suggested_questions(inv.scan_type, active, bundle),
    }
