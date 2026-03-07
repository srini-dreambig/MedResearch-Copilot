from fastapi import APIRouter, HTTPException, Depends, Request, Query
from fastapi.responses import StreamingResponse
from models.schemas import User, ChatRequest
from routes.auth import get_current_user
from services.reasoning import run_multi_agent_reasoning, run_simple_chat, AVAILABLE_MODELS
from db import db
import uuid
import json
import asyncio
import logging
from datetime import datetime, timezone

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api")


@router.get("/chat/models")
async def get_available_models():
    return AVAILABLE_MODELS


@router.post("/chat/message")
async def chat_message(req: ChatRequest, user: User = Depends(get_current_user)):
    try:
        result = await run_multi_agent_reasoning(req.message, req.session_id, req.provider, req.model)
    except Exception as e:
        logger.error(f"Multi-agent error, falling back: {e}")
        result = await run_simple_chat(req.message, req.session_id, req.provider, req.model)

    # Save messages
    await db.chat_messages.insert_one({
        "message_id": f"msg_{uuid.uuid4().hex[:12]}", "session_id": req.session_id,
        "user_id": user.user_id, "role": "user", "content": req.message,
        "citations": [], "model_used": None, "created_at": datetime.now(timezone.utc).isoformat()
    })
    await db.chat_messages.insert_one({
        "message_id": f"msg_{uuid.uuid4().hex[:12]}", "session_id": req.session_id,
        "user_id": user.user_id, "role": "assistant", "content": result["response"],
        "citations": result["citations"], "model_used": result["model_used"],
        "agents_used": result.get("agents_used", []),
        "created_at": datetime.now(timezone.utc).isoformat()
    })

    return {
        "response": result["response"], "citations": result["citations"],
        "model_used": result["model_used"], "agents_used": result.get("agents_used", []),
        "message_id": f"msg_{uuid.uuid4().hex[:12]}"
    }


@router.post("/chat/stream")
async def chat_stream(req: ChatRequest, request: Request):
    session_token = request.cookies.get("session_token")
    if not session_token:
        auth_header = request.headers.get("Authorization")
        if auth_header and auth_header.startswith("Bearer "):
            session_token = auth_header.split(" ")[1]
    if not session_token:
        raise HTTPException(status_code=401, detail="Not authenticated")

    session_doc = await db.user_sessions.find_one({"session_token": session_token}, {"_id": 0})
    if not session_doc:
        raise HTTPException(status_code=401, detail="Invalid session")
    user_doc = await db.users.find_one({"user_id": session_doc["user_id"]}, {"_id": 0})
    if not user_doc:
        raise HTTPException(status_code=401, detail="User not found")

    async def generate():
        try:
            result = await run_multi_agent_reasoning(req.message, req.session_id, req.provider, req.model)

            yield f"data: {json.dumps({'type': 'citations', 'data': result['citations']})}\n\n"
            yield f"data: {json.dumps({'type': 'agents', 'data': result.get('agents_used', [])})}\n\n"

            response = result["response"]
            chunk_size = 50
            for i in range(0, len(response), chunk_size):
                yield f"data: {json.dumps({'type': 'content', 'data': response[i:i+chunk_size]})}\n\n"
                await asyncio.sleep(0.02)

            # Save messages
            await db.chat_messages.insert_one({
                "message_id": f"msg_{uuid.uuid4().hex[:12]}", "session_id": req.session_id,
                "user_id": user_doc["user_id"], "role": "user", "content": req.message,
                "citations": [], "model_used": None, "created_at": datetime.now(timezone.utc).isoformat()
            })
            await db.chat_messages.insert_one({
                "message_id": f"msg_{uuid.uuid4().hex[:12]}", "session_id": req.session_id,
                "user_id": user_doc["user_id"], "role": "assistant", "content": response,
                "citations": result["citations"], "model_used": result["model_used"],
                "agents_used": result.get("agents_used", []),
                "created_at": datetime.now(timezone.utc).isoformat()
            })

            yield f"data: {json.dumps({'type': 'done', 'model_used': result['model_used'], 'agents_used': result.get('agents_used', [])})}\n\n"
        except Exception as e:
            logger.error(f"Stream error: {e}")
            yield f"data: {json.dumps({'type': 'error', 'data': str(e)})}\n\n"

    return StreamingResponse(generate(), media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "Connection": "keep-alive", "X-Accel-Buffering": "no"})


@router.get("/chat/history/{session_id}")
async def get_chat_history(session_id: str, user: User = Depends(get_current_user)):
    messages = await db.chat_messages.find(
        {"session_id": session_id, "user_id": user.user_id}, {"_id": 0}
    ).sort("created_at", 1).to_list(100)
    return {"messages": messages, "session_id": session_id}


@router.get("/chat/sessions")
async def get_chat_sessions(user: User = Depends(get_current_user)):
    pipeline = [
        {"$match": {"user_id": user.user_id}},
        {"$group": {"_id": "$session_id", "last_message": {"$last": "$content"},
            "message_count": {"$sum": 1}, "created_at": {"$first": "$created_at"}}},
        {"$sort": {"created_at": -1}}, {"$limit": 20}
    ]
    sessions = await db.chat_messages.aggregate(pipeline).to_list(20)
    return {"sessions": sessions}


@router.delete("/chat/session/{session_id}")
async def delete_chat_session(session_id: str, user: User = Depends(get_current_user)):
    result = await db.chat_messages.delete_many({"session_id": session_id, "user_id": user.user_id})
    return {"deleted": result.deleted_count}
