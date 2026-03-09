from fastapi import APIRouter, HTTPException, Depends, Request, Query
from fastapi.responses import StreamingResponse
from models.schemas import User, ChatRequest
from routes.auth import get_current_user
from services.reasoning import run_multi_agent_reasoning, run_simple_chat, AVAILABLE_MODELS
from emergentintegrations.llm.chat import LlmChat, UserMessage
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
            # Send an initial event immediately to keep the connection alive
            yield f"data: {json.dumps({'type': 'status', 'data': 'Activating multi-agent reasoning...'})}\n\n"

            # Build context first
            from services.reasoning import _build_context, _select_agents, AGENT_DEFINITIONS, AGENT_MODEL_MAP, ORCHESTRATOR_MODEL, _map_model
            import os
            api_key = os.environ.get("EMERGENT_LLM_KEY")
            provider, model = _map_model(req.provider, req.model)

            context, graph_context, citations, context_papers = await _build_context(req.message)
            yield f"data: {json.dumps({'type': 'citations', 'data': citations})}\n\n"

            selected_agents = _select_agents(req.message)
            yield f"data: {json.dumps({'type': 'status', 'data': f'Consulting {len(selected_agents)} specialist agents...'})}\n\n"

            # Run agents one by one, streaming progress
            agent_responses = {}
            for agent_key in selected_agents:
                agent_def = AGENT_DEFINITIONS[agent_key]
                agent_provider, agent_model = AGENT_MODEL_MAP.get(agent_key, (provider, model))
                yield f"data: {json.dumps({'type': 'agent_start', 'data': {'key': agent_key, 'name': agent_def['name'], 'model': f'{agent_provider}/{agent_model}'}})}\n\n"

                system_msg = agent_def["system"]
                if context:
                    system_msg += f"\n\n{context}"
                if graph_context:
                    system_msg += f"\n\n{graph_context}"

                chat = LlmChat(api_key=api_key, session_id=f"{agent_key}_{req.session_id}", system_message=system_msg)
                chat.with_model(agent_provider, agent_model)
                try:
                    response = await chat.send_message(UserMessage(text=req.message))
                    agent_responses[agent_key] = {"name": agent_def["name"], "response": response, "model": f"{agent_provider}/{agent_model}"}
                except Exception as e:
                    logger.error(f"Agent {agent_key} error: {e}")
                    agent_responses[agent_key] = {"name": agent_def["name"], "response": "[Agent error]", "model": "error"}

                yield f"data: {json.dumps({'type': 'agent_done', 'data': {'key': agent_key, 'name': agent_def['name']}})}\n\n"

            # Orchestrator synthesis
            yield f"data: {json.dumps({'type': 'status', 'data': 'Synthesizing insights from all agents...'})}\n\n"

            orch_provider, orch_model = ORCHESTRATOR_MODEL
            synthesis_prompt = f"User Query: {req.message}\n\nAgent Analyses:\n"
            for key, resp in agent_responses.items():
                synthesis_prompt += f"\n--- {resp['name']} ---\n{resp['response']}\n"
            synthesis_prompt += "\nProvide a unified response that integrates all perspectives, cites papers using [1],[2] format, notes evidence strength, and gives clear implications."

            orchestrator = LlmChat(
                api_key=api_key, session_id=f"orchestrator_{req.session_id}",
                system_message="You are a senior medical research synthesizer. Create unified, well-cited responses from multiple specialist analyses."
            )
            orchestrator.with_model(orch_provider, orch_model)
            try:
                final_response = await orchestrator.send_message(UserMessage(text=synthesis_prompt))
            except Exception as e:
                logger.error(f"Orchestrator error: {e}")
                final_response = "\n\n".join([f"**{r['name']}:**\n{r['response']}" for r in agent_responses.values()])

            agents_used = [{"key": k, "name": v["name"], "model": v.get("model", "")} for k, v in agent_responses.items()]
            agents_used.append({"key": "orchestrator", "name": "Research Orchestrator", "model": f"{orch_provider}/{orch_model}"})
            model_used = f"mixed ({', '.join(set(v.get('model','') for v in agent_responses.values()))})"

            yield f"data: {json.dumps({'type': 'agents', 'data': agents_used})}\n\n"

            # Stream the final response in chunks
            chunk_size = 50
            for i in range(0, len(final_response), chunk_size):
                yield f"data: {json.dumps({'type': 'content', 'data': final_response[i:i+chunk_size]})}\n\n"
                await asyncio.sleep(0.02)

            # Save messages
            await db.chat_messages.insert_one({
                "message_id": f"msg_{uuid.uuid4().hex[:12]}", "session_id": req.session_id,
                "user_id": user_doc["user_id"], "role": "user", "content": req.message,
                "citations": [], "model_used": None, "created_at": datetime.now(timezone.utc).isoformat()
            })
            await db.chat_messages.insert_one({
                "message_id": f"msg_{uuid.uuid4().hex[:12]}", "session_id": req.session_id,
                "user_id": user_doc["user_id"], "role": "assistant", "content": final_response,
                "citations": citations, "model_used": model_used,
                "agents_used": agents_used,
                "created_at": datetime.now(timezone.utc).isoformat()
            })

            yield f"data: {json.dumps({'type': 'done', 'model_used': model_used, 'agents_used': agents_used})}\n\n"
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
