"""CRUD operations for scan-isolated TRUSTRA AI investigations & Copilot conversations."""
from __future__ import annotations

import json
import uuid
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple

from fastapi import HTTPException
from sqlalchemy.orm import Session

from backend.models.database import AgentConversation, AgentMessage, ScanInvestigation
from backend.security.privacy import hash_content, redact_sensitive

MAX_HISTORY_MESSAGES = 40


def normalize_owner_token(raw_token: Optional[str]) -> str:
    cleaned = (raw_token or "").strip()
    if not cleaned:
        return "public_demo"
    return cleaned[:64]


def create_scan_investigation(
    db: Session,
    *,
    scan_id: str,
    scan_type: str,
    owner_token: str,
    state: str,
    raw_input: str,
    original_report: Dict[str, Any],
    evidence_bundle: Dict[str, Any],
    ocr_confidence: Optional[float] = None,
) -> Tuple[ScanInvestigation, AgentConversation]:
    redacted_preview = redact_sensitive(raw_input.strip())[:480]
    inv = ScanInvestigation(
        scan_id=scan_id,
        scan_type=scan_type,
        owner_token=normalize_owner_token(owner_token),
        state=state,
        input_hash=hash_content(raw_input),
        sanitized_preview=redacted_preview,
        ocr_confidence=ocr_confidence,
        original_report_json=json.dumps(original_report, default=str),
        updated_report_json=None,
        evidence_json=json.dumps(evidence_bundle, default=str),
        context_answers_json="{}",
    )
    conv = AgentConversation(
        conversation_id=uuid.uuid4().hex,
        scan_id=scan_id,
        scan_type=scan_type,
        owner_token=normalize_owner_token(owner_token),
    )
    db.add(inv)
    db.add(conv)
    db.commit()
    db.refresh(inv)
    db.refresh(conv)
    return inv, conv


def get_authorized_scan(
    db: Session, scan_id: str, owner_token: Optional[str]
) -> Tuple[ScanInvestigation, AgentConversation]:
    inv = db.query(ScanInvestigation).filter(ScanInvestigation.scan_id == scan_id).first()
    if inv is None:
        raise HTTPException(status_code=404, detail="Scan investigation not found.")

    req_owner = normalize_owner_token(owner_token)
    if inv.owner_token != "public_demo" and inv.owner_token != req_owner:
        raise HTTPException(
            status_code=403,
            detail="Access denied: this scan belongs to a different investigation session.",
        )

    conv = (
        db.query(AgentConversation)
        .filter(AgentConversation.scan_id == scan_id)
        .first()
    )
    if conv is None:
        conv = AgentConversation(
            conversation_id=uuid.uuid4().hex,
            scan_id=scan_id,
            scan_type=inv.scan_type,
            owner_token=inv.owner_token,
        )
        db.add(conv)
        db.commit()
        db.refresh(conv)

    return inv, conv


def update_scan_context_and_report(
    db: Session,
    inv: ScanInvestigation,
    *,
    state: str,
    context_answers: Dict[str, str],
    updated_report: Optional[Dict[str, Any]] = None,
    evidence_bundle: Optional[Dict[str, Any]] = None,
) -> ScanInvestigation:
    inv.state = state
    inv.context_answers_json = json.dumps(context_answers, default=str)
    if updated_report is not None:
        inv.updated_report_json = json.dumps(updated_report, default=str)
    if evidence_bundle is not None:
        inv.evidence_json = json.dumps(evidence_bundle, default=str)
    inv.updated_at = datetime.utcnow()
    db.add(inv)
    db.commit()
    db.refresh(inv)
    return inv


def append_agent_message(
    db: Session,
    *,
    conversation_id: str,
    scan_id: str,
    role: str,
    content: str,
    structured: Optional[Dict[str, Any]] = None,
) -> AgentMessage:
    safe_content = redact_sensitive(content)[:4000]
    msg = AgentMessage(
        conversation_id=conversation_id,
        scan_id=scan_id,
        role=role,
        content=safe_content,
        structured_json=json.dumps(structured, default=str) if structured else None,
    )
    db.add(msg)
    db.commit()
    db.refresh(msg)

    # Enforce bounded conversation history
    msgs = (
        db.query(AgentMessage)
        .filter(AgentMessage.conversation_id == conversation_id)
        .order_by(AgentMessage.id.asc())
        .all()
    )
    if len(msgs) > MAX_HISTORY_MESSAGES:
        excess = msgs[: len(msgs) - MAX_HISTORY_MESSAGES]
        for old in excess:
            db.delete(old)
        db.commit()

    return msg


def get_conversation_messages(
    db: Session, conversation_id: str, limit: int = MAX_HISTORY_MESSAGES
) -> List[Dict[str, Any]]:
    rows = (
        db.query(AgentMessage)
        .filter(AgentMessage.conversation_id == conversation_id)
        .order_by(AgentMessage.id.asc())
        .limit(limit)
        .all()
    )
    out: List[Dict[str, Any]] = []
    for r in rows:
        out.append({
            "id": r.id,
            "role": r.role,
            "content": r.content,
            "structured": json.loads(r.structured_json) if r.structured_json else None,
            "created_at": r.created_at,
        })
    return out


def reset_conversation_messages(
    db: Session, inv: ScanInvestigation, conv: AgentConversation
) -> AgentConversation:
    db.query(AgentMessage).filter(AgentMessage.conversation_id == conv.conversation_id).delete()
    conv.conversation_id = uuid.uuid4().hex
    conv.updated_at = datetime.utcnow()
    db.add(conv)
    db.commit()
    db.refresh(conv)
    return conv
