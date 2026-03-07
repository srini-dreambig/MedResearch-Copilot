from fastapi import APIRouter, HTTPException, Depends
from models.schemas import User, CreateAlertRequest
from routes.auth import get_current_user
from routes.papers import process_and_store_paper, embed_papers_batch
from services.ingestion import fetch_pubmed_papers, fetch_pmc_papers, fetch_biorxiv_papers
from db import db
import uuid
import logging
from datetime import datetime, timezone

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api")


@router.post("/alerts/create")
async def create_alert(req: CreateAlertRequest, user: User = Depends(get_current_user)):
    alert = {
        "alert_id": f"alert_{uuid.uuid4().hex[:12]}", "user_id": user.user_id,
        "name": req.name, "query": req.query, "sources": req.sources,
        "frequency": req.frequency, "entity_filters": req.entity_filters,
        "enabled": True, "last_run": None, "matches_count": 0,
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    await db.research_alerts.insert_one(alert)
    alert.pop("_id", None)
    return {"message": "Alert created", "alert": alert}


@router.get("/alerts")
async def get_alerts(user: User = Depends(get_current_user)):
    alerts = await db.research_alerts.find({"user_id": user.user_id}, {"_id": 0}).to_list(100)
    return {"alerts": alerts}


@router.get("/alerts/{alert_id}")
async def get_alert(alert_id: str, user: User = Depends(get_current_user)):
    alert = await db.research_alerts.find_one({"alert_id": alert_id, "user_id": user.user_id}, {"_id": 0})
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")
    matches = await db.alert_matches.find({"alert_id": alert_id}, {"_id": 0}).sort("matched_at", -1).to_list(50)
    papers = []
    for match in matches:
        paper = await db.papers.find_one({"paper_id": match["paper_id"]}, {"_id": 0})
        if paper:
            papers.append(paper)
    return {"alert": alert, "matches": matches, "papers": papers}


@router.put("/alerts/{alert_id}")
async def update_alert(alert_id: str, req: CreateAlertRequest, user: User = Depends(get_current_user)):
    result = await db.research_alerts.update_one(
        {"alert_id": alert_id, "user_id": user.user_id},
        {"$set": {"name": req.name, "query": req.query, "sources": req.sources,
            "frequency": req.frequency, "entity_filters": req.entity_filters}}
    )
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Alert not found")
    return {"message": "Alert updated"}


@router.delete("/alerts/{alert_id}")
async def delete_alert(alert_id: str, user: User = Depends(get_current_user)):
    result = await db.research_alerts.delete_one({"alert_id": alert_id, "user_id": user.user_id})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Alert not found")
    await db.alert_matches.delete_many({"alert_id": alert_id})
    return {"message": "Alert deleted"}


@router.post("/alerts/{alert_id}/toggle")
async def toggle_alert(alert_id: str, user: User = Depends(get_current_user)):
    alert = await db.research_alerts.find_one({"alert_id": alert_id, "user_id": user.user_id}, {"_id": 0})
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")
    new_status = not alert.get("enabled", True)
    await db.research_alerts.update_one({"alert_id": alert_id}, {"$set": {"enabled": new_status}})
    return {"message": f"Alert {'enabled' if new_status else 'disabled'}", "enabled": new_status}


@router.post("/alerts/{alert_id}/run")
async def run_alert(alert_id: str, user: User = Depends(get_current_user)):
    alert = await db.research_alerts.find_one({"alert_id": alert_id, "user_id": user.user_id}, {"_id": 0})
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")

    new_matches = 0
    for source in alert["sources"]:
        try:
            if source == "pubmed":
                papers = await fetch_pubmed_papers(alert["query"], 20)
            elif source == "pmc":
                papers = await fetch_pmc_papers(alert["query"], 20)
            elif source == "biorxiv":
                papers = await fetch_biorxiv_papers(alert["query"], 20, "biorxiv")
            elif source == "medrxiv":
                papers = await fetch_biorxiv_papers(alert["query"], 20, "medrxiv")
            else:
                continue
            for paper_data in papers:
                paper_id = await process_and_store_paper(paper_data)
                if paper_id:
                    if alert.get("entity_filters"):
                        paper = await db.papers.find_one({"paper_id": paper_id}, {"_id": 0})
                        if paper:
                            matches_filter = False
                            for etype, evals in alert["entity_filters"].items():
                                paper_entities = paper.get("entities", {}).get(etype, [])
                                if any(v.lower() in [e.lower() for e in paper_entities] for v in evals):
                                    matches_filter = True
                                    break
                            if not matches_filter:
                                continue
                    existing_match = await db.alert_matches.find_one({"alert_id": alert_id, "paper_id": paper_id})
                    if not existing_match:
                        await db.alert_matches.insert_one({
                            "match_id": f"match_{uuid.uuid4().hex[:12]}", "alert_id": alert_id,
                            "paper_id": paper_id, "matched_at": datetime.now(timezone.utc).isoformat(), "seen": False
                        })
                        new_matches += 1
        except Exception as e:
            logger.error(f"Alert run [{source}]: {e}")

    await db.research_alerts.update_one({"alert_id": alert_id},
        {"$set": {"last_run": datetime.now(timezone.utc).isoformat()}, "$inc": {"matches_count": new_matches}})
    await embed_papers_batch()
    return {"message": "Alert run complete", "new_matches": new_matches}


@router.get("/alerts/matches/unread")
async def get_unread_matches(user: User = Depends(get_current_user)):
    alerts = await db.research_alerts.find({"user_id": user.user_id}, {"alert_id": 1}).to_list(100)
    alert_ids = [a["alert_id"] for a in alerts]
    unread_count = await db.alert_matches.count_documents({"alert_id": {"$in": alert_ids}, "seen": False})
    return {"unread_count": unread_count}


@router.post("/alerts/matches/mark-read")
async def mark_matches_read(user: User = Depends(get_current_user)):
    alerts = await db.research_alerts.find({"user_id": user.user_id}, {"alert_id": 1}).to_list(100)
    alert_ids = [a["alert_id"] for a in alerts]
    result = await db.alert_matches.update_many({"alert_id": {"$in": alert_ids}, "seen": False}, {"$set": {"seen": True}})
    return {"message": f"Marked {result.modified_count} matches as read"}
