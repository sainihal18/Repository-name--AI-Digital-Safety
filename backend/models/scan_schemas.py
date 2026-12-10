"""Pydantic schemas for TRUSTRA AI scan-isolated Multi-Agent Copilot investigations."""
from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field, field_validator


class InvestigationState(str, Enum):
    SCAN_COMPLETED = "SCAN_COMPLETED"
    INITIAL_FINDINGS_READY = "INITIAL_FINDINGS_READY"
    CONTEXT_REQUIRED = "CONTEXT_REQUIRED"
    QUESTIONS_GENERATED = "QUESTIONS_GENERATED"
    WAITING_FOR_USER_ANSWER = "WAITING_FOR_USER_ANSWER"
    CONTEXT_UPDATED = "CONTEXT_UPDATED"
    SPECIALIST_REVIEW = "SPECIALIST_REVIEW"
    EVIDENCE_VERIFICATION = "EVIDENCE_VERIFICATION"
    FINAL_ASSESSMENT_READY = "FINAL_ASSESSMENT_READY"
    FOLLOW_UP_CHAT = "FOLLOW_UP_CHAT"


class ScanCreateSMSRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=2000)
    sender: Optional[str] = Field(None, max_length=64)

    @field_validator("message")
    @classmethod
    def not_blank(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("message must not be blank")
        return v


class ScanCreateURLRequest(BaseModel):
    url: str = Field(..., min_length=4, max_length=2048)

    @field_validator("url")
    @classmethod
    def not_blank(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("url must not be blank")
        return v


class AgentQuestion(BaseModel):
    id: str
    text: str
    reason: str = ""
    why_asked: str = ""
    related_evidence_ids: List[str] = Field(default_factory=list)
    uncertainty_addressed: str = ""
    impact_on_next_step: str = ""
    priority: str = "medium"  # high | medium | low
    answer_type: str = "yes_no_notsure"  # yes_no | yes_no_notsure | choice | text
    type: str = "YES_NO_NOTSURE"  # legacy UI compatibility
    options: List[str] = Field(default_factory=lambda: ["YES", "NO", "NOT SURE"])


class AgentAnswerRequest(BaseModel):
    answers: Dict[str, str] = Field(..., min_length=1)


class AgentChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=2000)
    stream: bool = False

    @field_validator("message")
    @classmethod
    def not_blank(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("message must not be blank")
        return v


class SpecialistFinding(BaseModel):
    agent_name: str
    summary: str
    evidence_refs: List[str] = Field(default_factory=list)
    uncertainties: List[str] = Field(default_factory=list)
    latency_ms: int = 0


class VerificationReport(BaseModel):
    verified: bool
    supported_claims: List[str] = Field(default_factory=list)
    rejected_or_unverified_claims: List[str] = Field(default_factory=list)
    contradictions: List[str] = Field(default_factory=list)
    prompt_injection_detected: bool = False


class FlowchartNodeSchema(BaseModel):
    id: str
    label: str
    detail: str
    status: str = "info"


class FlowchartEdgeSchema(BaseModel):
    from_id: str = Field(..., alias="from")
    to: str
    label: Optional[str] = None

    model_config = {"populate_by_name": True}


class FlowchartSchema(BaseModel):
    title: str
    nodes: List[FlowchartNodeSchema]
    edges: List[Dict[str, Optional[str]]]


class AgentChatResponse(BaseModel):
    scan_id: str
    conversation_id: str
    scan_type: str
    state: InvestigationState
    reply: str
    verified_evidence_summary: List[str] = Field(default_factory=list)
    confirmed_findings: List[str] = Field(default_factory=list)
    evidence_against_verdict: List[str] = Field(default_factory=list)
    unverified_items: List[str] = Field(default_factory=list)
    unverified_information: List[str] = Field(default_factory=list)
    recommended_actions: List[str] = Field(default_factory=list)
    suggested_questions: List[str] = Field(default_factory=list)
    follow_up_questions: List[AgentQuestion] = Field(default_factory=list)
    investigation_summary: str = ""
    investigation_status: str = "awaiting_user_context"
    specialists: List[SpecialistFinding] = Field(default_factory=list)
    verification: Optional[VerificationReport] = None
    flowchart: Optional[Dict[str, Any]] = None
    used_openai: bool = False
    ai_disclaimer: str = (
        "AI explanations summarize verified scan evidence. Final verdicts come from deterministic detection and verification rules."
    )


class AgentHistoryMessage(BaseModel):
    id: int
    role: str
    content: str
    structured: Optional[Dict[str, Any]] = None
    created_at: datetime


class ScanInvestigationResponse(BaseModel):
    scan_id: str
    conversation_id: str
    scan_type: str
    state: InvestigationState
    sanitized_preview: str
    ocr_confidence: Optional[float] = None
    original_report: Dict[str, Any]
    updated_report: Optional[Dict[str, Any]] = None
    evidence_bundle: Dict[str, Any]
    context_answers: Dict[str, str] = Field(default_factory=dict)
    questions: List[AgentQuestion] = Field(default_factory=list)
    suggested_questions: List[str] = Field(default_factory=list)
    initial_copilot_message: Optional[AgentChatResponse] = None
    created_at: datetime
