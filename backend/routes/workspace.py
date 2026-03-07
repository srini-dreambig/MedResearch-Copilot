from fastapi import APIRouter, HTTPException, Depends
from models.schemas import User, WorkspaceCreateRequest, WorkspaceAnnotationRequest, CollaborationInviteRequest, CommentRequest
from routes.auth import get_current_user
from db import db
import uuid
import logging
from datetime import datetime, timezone

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api")


# ====================== WORKSPACE ======================

@router.post("/workspace/create")
async def create_workspace(req: WorkspaceCreateRequest, user: User = Depends(get_current_user)):
    workspace = {
        "workspace_id": f"ws_{uuid.uuid4().hex[:12]}",
        "owner_id": user.user_id,
        "name": req.name,
        "description": req.description,
        "paper_ids": [],
        "collaborators": [],
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    await db.workspaces.insert_one(workspace)
    workspace.pop("_id", None)
    return {"message": "Workspace created", "workspace": workspace}


@router.get("/workspace/list")
async def list_workspaces(user: User = Depends(get_current_user)):
    owned = await db.workspaces.find({"owner_id": user.user_id}, {"_id": 0}).to_list(100)
    shared = await db.workspaces.find(
        {"collaborators": {"$elemMatch": {"user_id": user.user_id}}}, {"_id": 0}
    ).to_list(100)
    for ws in shared:
        ws["is_shared"] = True
    return {"workspaces": owned + shared}


@router.get("/workspace/{workspace_id}")
async def get_workspace(workspace_id: str, user: User = Depends(get_current_user)):
    ws = await db.workspaces.find_one({"workspace_id": workspace_id}, {"_id": 0})
    if not ws:
        raise HTTPException(status_code=404, detail="Workspace not found")
    has_access = ws["owner_id"] == user.user_id or any(
        c["user_id"] == user.user_id for c in ws.get("collaborators", [])
    )
    if not has_access:
        raise HTTPException(status_code=403, detail="Access denied")

    papers = []
    for pid in ws.get("paper_ids", []):
        paper = await db.papers.find_one({"paper_id": pid}, {"_id": 0})
        if paper:
            annotations = await db.annotations.find(
                {"workspace_id": workspace_id, "paper_id": pid}, {"_id": 0}
            ).to_list(100)
            paper["annotations"] = annotations
            papers.append(paper)

    comments = await db.comments.find(
        {"workspace_id": workspace_id}, {"_id": 0}
    ).sort("created_at", -1).to_list(50)

    return {"workspace": ws, "papers": papers, "comments": comments}


@router.post("/workspace/{workspace_id}/add-paper")
async def add_paper_to_workspace(workspace_id: str, paper_id: str, user: User = Depends(get_current_user)):
    ws = await db.workspaces.find_one({"workspace_id": workspace_id}, {"_id": 0})
    if not ws:
        raise HTTPException(status_code=404, detail="Workspace not found")
    has_access = ws["owner_id"] == user.user_id or any(
        c["user_id"] == user.user_id and c["role"] in ("editor", "admin") for c in ws.get("collaborators", [])
    )
    if not has_access:
        raise HTTPException(status_code=403, detail="Access denied")

    paper = await db.papers.find_one({"paper_id": paper_id}, {"_id": 0})
    if not paper:
        raise HTTPException(status_code=404, detail="Paper not found")

    await db.workspaces.update_one(
        {"workspace_id": workspace_id},
        {"$addToSet": {"paper_ids": paper_id}}
    )
    return {"message": "Paper added to workspace"}


@router.delete("/workspace/{workspace_id}/remove-paper/{paper_id}")
async def remove_paper_from_workspace(workspace_id: str, paper_id: str, user: User = Depends(get_current_user)):
    ws = await db.workspaces.find_one({"workspace_id": workspace_id}, {"_id": 0})
    if not ws:
        raise HTTPException(status_code=404, detail="Workspace not found")
    if ws["owner_id"] != user.user_id:
        raise HTTPException(status_code=403, detail="Only owner can remove papers")
    await db.workspaces.update_one({"workspace_id": workspace_id}, {"$pull": {"paper_ids": paper_id}})
    await db.annotations.delete_many({"workspace_id": workspace_id, "paper_id": paper_id})
    return {"message": "Paper removed from workspace"}


@router.delete("/workspace/{workspace_id}")
async def delete_workspace(workspace_id: str, user: User = Depends(get_current_user)):
    ws = await db.workspaces.find_one({"workspace_id": workspace_id}, {"_id": 0})
    if not ws:
        raise HTTPException(status_code=404, detail="Workspace not found")
    if ws["owner_id"] != user.user_id:
        raise HTTPException(status_code=403, detail="Only owner can delete workspace")
    await db.workspaces.delete_one({"workspace_id": workspace_id})
    await db.annotations.delete_many({"workspace_id": workspace_id})
    await db.comments.delete_many({"workspace_id": workspace_id})
    return {"message": "Workspace deleted"}


# ====================== ANNOTATIONS ======================

@router.post("/workspace/{workspace_id}/annotate")
async def create_annotation(workspace_id: str, req: WorkspaceAnnotationRequest, user: User = Depends(get_current_user)):
    ws = await db.workspaces.find_one({"workspace_id": workspace_id}, {"_id": 0})
    if not ws:
        raise HTTPException(status_code=404, detail="Workspace not found")

    annotation = {
        "annotation_id": f"ann_{uuid.uuid4().hex[:12]}",
        "workspace_id": workspace_id,
        "paper_id": req.paper_id,
        "user_id": user.user_id,
        "user_name": user.name,
        "content": req.content,
        "highlight_text": req.highlight_text,
        "tags": req.tags,
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    await db.annotations.insert_one(annotation)
    annotation.pop("_id", None)
    return {"message": "Annotation created", "annotation": annotation}


@router.delete("/workspace/annotation/{annotation_id}")
async def delete_annotation(annotation_id: str, user: User = Depends(get_current_user)):
    result = await db.annotations.delete_one({"annotation_id": annotation_id, "user_id": user.user_id})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Annotation not found")
    return {"message": "Annotation deleted"}


# ====================== COLLABORATION ======================

@router.post("/workspace/{workspace_id}/invite")
async def invite_collaborator(workspace_id: str, req: CollaborationInviteRequest, user: User = Depends(get_current_user)):
    ws = await db.workspaces.find_one({"workspace_id": workspace_id}, {"_id": 0})
    if not ws:
        raise HTTPException(status_code=404, detail="Workspace not found")
    if ws["owner_id"] != user.user_id:
        raise HTTPException(status_code=403, detail="Only owner can invite")

    invitee = await db.users.find_one({"email": req.email}, {"_id": 0})
    if not invitee:
        raise HTTPException(status_code=404, detail="User not found")

    existing = any(c["user_id"] == invitee["user_id"] for c in ws.get("collaborators", []))
    if existing:
        return {"message": "User already a collaborator"}

    await db.workspaces.update_one(
        {"workspace_id": workspace_id},
        {"$push": {"collaborators": {
            "user_id": invitee["user_id"], "email": req.email,
            "name": invitee["name"], "role": req.role,
            "invited_at": datetime.now(timezone.utc).isoformat()
        }}}
    )
    return {"message": f"Invited {req.email} as {req.role}"}


@router.delete("/workspace/{workspace_id}/collaborator/{collaborator_user_id}")
async def remove_collaborator(workspace_id: str, collaborator_user_id: str, user: User = Depends(get_current_user)):
    ws = await db.workspaces.find_one({"workspace_id": workspace_id}, {"_id": 0})
    if not ws:
        raise HTTPException(status_code=404, detail="Workspace not found")
    if ws["owner_id"] != user.user_id:
        raise HTTPException(status_code=403, detail="Only owner can remove")
    await db.workspaces.update_one(
        {"workspace_id": workspace_id},
        {"$pull": {"collaborators": {"user_id": collaborator_user_id}}}
    )
    return {"message": "Collaborator removed"}


# ====================== COMMENTS ======================

@router.post("/workspace/comment")
async def create_comment(req: CommentRequest, user: User = Depends(get_current_user)):
    ws = await db.workspaces.find_one({"workspace_id": req.workspace_id}, {"_id": 0})
    if not ws:
        raise HTTPException(status_code=404, detail="Workspace not found")

    comment = {
        "comment_id": f"cmt_{uuid.uuid4().hex[:12]}",
        "workspace_id": req.workspace_id,
        "paper_id": req.paper_id,
        "user_id": user.user_id,
        "user_name": user.name,
        "user_picture": user.picture,
        "content": req.content,
        "parent_id": req.parent_id,
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    await db.comments.insert_one(comment)
    comment.pop("_id", None)
    return {"message": "Comment posted", "comment": comment}


@router.delete("/workspace/comment/{comment_id}")
async def delete_comment(comment_id: str, user: User = Depends(get_current_user)):
    result = await db.comments.delete_one({"comment_id": comment_id, "user_id": user.user_id})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Comment not found")
    return {"message": "Comment deleted"}
