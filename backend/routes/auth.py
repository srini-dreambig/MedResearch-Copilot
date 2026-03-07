from fastapi import APIRouter, HTTPException, Depends, Response, Request
from datetime import datetime, timezone, timedelta
from models.schemas import User, SessionRequest, UpdatePreferencesRequest
from db import db
import httpx
import uuid
import logging

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api")


async def get_current_user(request: Request) -> User:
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

    expires_at = session_doc["expires_at"]
    if isinstance(expires_at, str):
        expires_at = datetime.fromisoformat(expires_at)
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    if expires_at < datetime.now(timezone.utc):
        raise HTTPException(status_code=401, detail="Session expired")

    user_doc = await db.users.find_one({"user_id": session_doc["user_id"]}, {"_id": 0})
    if not user_doc:
        raise HTTPException(status_code=401, detail="User not found")
    if isinstance(user_doc.get('created_at'), str):
        user_doc['created_at'] = datetime.fromisoformat(user_doc['created_at'])
    return User(**user_doc)


@router.post("/auth/session")
async def create_session(request: SessionRequest, response: Response):
    async with httpx.AsyncClient() as http_client:
        try:
            resp = await http_client.get(
                "https://demobackend.emergentagent.com/auth/v1/env/oauth/session-data",
                headers={"X-Session-ID": request.session_id}
            )
            if resp.status_code != 200:
                raise HTTPException(status_code=401, detail="Invalid session")
            user_data = resp.json()
        except Exception as e:
            logger.error(f"Auth error: {e}")
            raise HTTPException(status_code=401, detail="Authentication failed")

    user_id = f"user_{uuid.uuid4().hex[:12]}"
    existing_user = await db.users.find_one({"email": user_data["email"]}, {"_id": 0})

    if existing_user:
        user_id = existing_user["user_id"]
        await db.users.update_one({"user_id": user_id}, {"$set": {"name": user_data["name"], "picture": user_data.get("picture")}})
    else:
        await db.users.insert_one({
            "user_id": user_id, "email": user_data["email"], "name": user_data["name"],
            "picture": user_data.get("picture"), "preferred_model": "gpt-5.2",
            "preferred_provider": "openai", "theme": "light",
            "created_at": datetime.now(timezone.utc).isoformat()
        })

    session_token = f"sess_{uuid.uuid4().hex}"
    await db.user_sessions.insert_one({
        "session_id": str(uuid.uuid4()), "user_id": user_id,
        "session_token": session_token,
        "expires_at": (datetime.now(timezone.utc) + timedelta(days=7)).isoformat(),
        "created_at": datetime.now(timezone.utc).isoformat()
    })

    response.set_cookie(key="session_token", value=session_token, httponly=True, secure=True, samesite="none", path="/", max_age=7*24*60*60)
    return await db.users.find_one({"user_id": user_id}, {"_id": 0})


@router.get("/auth/me")
async def get_me(user: User = Depends(get_current_user)):
    return user.model_dump()


@router.post("/auth/logout")
async def logout(response: Response, user: User = Depends(get_current_user)):
    await db.user_sessions.delete_many({"user_id": user.user_id})
    response.delete_cookie(key="session_token", path="/")
    return {"message": "Logged out"}


@router.put("/auth/preferences")
async def update_preferences(req: UpdatePreferencesRequest, user: User = Depends(get_current_user)):
    updates = {}
    if req.preferred_model:
        updates["preferred_model"] = req.preferred_model
    if req.preferred_provider:
        updates["preferred_provider"] = req.preferred_provider
    if req.theme:
        updates["theme"] = req.theme
    if updates:
        await db.users.update_one({"user_id": user.user_id}, {"$set": updates})
    return await db.users.find_one({"user_id": user.user_id}, {"_id": 0})
