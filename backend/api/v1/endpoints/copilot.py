"""AI Cyber Copilot endpoints — structured ChatGPT/Claude-grade investigation."""
from __future__ import annotations

from typing import Any, Dict, List, Optional

from fastapi import APIRouter
from pydantic import BaseModel, Field

from backend.services.copilot_agent import run_copilot_investigation

router = APIRouter()


class ChatMessage(BaseModel):
    role: str  # "user" or "assistant"
    content: str


class CopilotRequest(BaseModel):
    message: str
    history: List[ChatMessage] = Field(default_factory=list)
    context: Optional[str] = None


class CopilotResponse(BaseModel):
    reply: str
    reasoning_steps: List[str] = Field(default_factory=list)
    flowchart: Optional[Dict[str, Any]] = None
    follow_up_questions: List[str] = Field(default_factory=list)
    suggested_actions: List[str] = Field(default_factory=list)
    detected_analysis: Optional[Dict[str, Any]] = None


@router.post("/copilot/chat", response_model=CopilotResponse)
async def cyber_copilot_chat(req: CopilotRequest):
    result = await run_copilot_investigation(
        message=req.message,
        history=[{"role": m.role, "content": m.content} for m in req.history],
        context=req.context,
    )
    return CopilotResponse(**result)
