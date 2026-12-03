import json
from typing import List
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.agents.graph import run_multi_agent_query
from app.core.security import sanitize_text
from app.database.session import get_db
from app.models import Conversation, Message
from app.schemas.operations import (
    AgentChatRequest,
    AgentChatResponse,
    ConversationOut,
    MessageOut,
)
from app.services.deps import AuthContext, get_auth_context

router = APIRouter(prefix="/agents", tags=["AI Multi-Agent Assistant"])


@router.get("/conversations", response_model=List[ConversationOut])
def list_conversations(ctx: AuthContext = Depends(get_auth_context), db: Session = Depends(get_db)):
    return (
        db.query(Conversation)
        .filter(Conversation.organization_id == ctx.organization_id, Conversation.user_id == ctx.user.id)
        .order_by(Conversation.updated_at.desc())
        .all()
    )


@router.get("/conversations/{conversation_id}/messages", response_model=List[MessageOut])
def list_messages(
    conversation_id: int,
    ctx: AuthContext = Depends(get_auth_context),
    db: Session = Depends(get_db),
):
    conv = (
        db.query(Conversation)
        .filter(
            Conversation.id == conversation_id,
            Conversation.organization_id == ctx.organization_id,
            Conversation.user_id == ctx.user.id,
        )
        .first()
    )
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found")
    return db.query(Message).filter(Message.conversation_id == conv.id).order_by(Message.id.asc()).all()


@router.delete("/conversations/{conversation_id}", status_code=204)
def delete_conversation(
    conversation_id: int,
    ctx: AuthContext = Depends(get_auth_context),
    db: Session = Depends(get_db),
):
    conv = (
        db.query(Conversation)
        .filter(
            Conversation.id == conversation_id,
            Conversation.organization_id == ctx.organization_id,
            Conversation.user_id == ctx.user.id,
        )
        .first()
    )
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found")
    db.delete(conv)
    db.commit()


@router.post("/chat", response_model=AgentChatResponse)
def chat_with_agents(
    payload: AgentChatRequest,
    ctx: AuthContext = Depends(get_auth_context),
    db: Session = Depends(get_db),
):
    clean_message = sanitize_text(payload.message) or ""
    if not clean_message:
        raise HTTPException(status_code=400, detail="Message cannot be empty")

    if payload.conversation_id:
        conv = (
            db.query(Conversation)
            .filter(
                Conversation.id == payload.conversation_id,
                Conversation.organization_id == ctx.organization_id,
                Conversation.user_id == ctx.user.id,
            )
            .first()
        )
        if not conv:
            raise HTTPException(status_code=404, detail="Conversation not found")
    else:
        conv = Conversation(
            organization_id=ctx.organization_id,
            user_id=ctx.user.id,
            title=clean_message[:60],
        )
        db.add(conv)
        db.flush()

    db.add(Message(conversation_id=conv.id, sender="user", content=clean_message))

    dept_id = ctx.department_id if ctx.member_role == "company_employee" else None
    result = run_multi_agent_query(
        db=db,
        query=clean_message,
        organization_id=ctx.organization_id,
        user_id=ctx.user.id,
        department_id=dept_id,
    )

    db.add(
        Message(
            conversation_id=conv.id,
            sender="assistant",
            content=result["reply"],
            agents_invoked=", ".join(result["agents_invoked"]),
            metadata_json=json.dumps({"provider_mode": result["provider_mode"]}),
        )
    )
    db.commit()

    return AgentChatResponse(
        conversation_id=conv.id,
        reply=result["reply"],
        agents_invoked=result["agents_invoked"],
        provider_mode=result["provider_mode"],
        structured_data=result["structured_data"],
    )
