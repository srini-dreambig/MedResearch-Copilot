from fastapi import APIRouter, HTTPException, Depends, Query
from models.schemas import User, GraphQueryRequest
from routes.auth import get_current_user
from services.nlp import detect_contradictions
from db import db
from typing import Optional
from datetime import datetime, timezone, timedelta

router = APIRouter(prefix="/api")


@router.post("/graph/query")
async def query_knowledge_graph(req: GraphQueryRequest, user: User = Depends(get_current_user)):
    entity = await db.entities.find_one({"name": req.entity_name.lower()}, {"_id": 0})
    if not entity:
        return {"entity": None, "relationships": [], "connected_entities": []}
    relationships = await db.relationships.find(
        {"$or": [{"source_name": req.entity_name.lower()}, {"target_name": req.entity_name.lower()}]}, {"_id": 0}
    ).to_list(100)
    connected_names = set()
    for rel in relationships:
        if rel["source_name"] != req.entity_name.lower():
            connected_names.add(rel["source_name"])
        if rel["target_name"] != req.entity_name.lower():
            connected_names.add(rel["target_name"])
    connected_entities = []
    for name in list(connected_names)[:20]:
        ent = await db.entities.find_one({"name": name}, {"_id": 0})
        if ent:
            connected_entities.append(ent)
    return {"entity": entity, "relationships": relationships, "connected_entities": connected_entities}


@router.get("/graph/stats")
async def get_graph_stats(user: User = Depends(get_current_user)):
    entity_count = await db.entities.count_documents({})
    relationship_count = await db.relationships.count_documents({})
    paper_count = await db.papers.count_documents({})
    entity_types = await db.entities.aggregate([
        {"$group": {"_id": "$entity_type", "count": {"$sum": 1}}}, {"$sort": {"count": -1}}
    ]).to_list(10)
    relationship_types = await db.relationships.aggregate([
        {"$group": {"_id": "$relationship_type", "count": {"$sum": 1}}}, {"$sort": {"count": -1}}
    ]).to_list(10)
    return {
        "total_entities": entity_count, "total_relationships": relationship_count,
        "total_papers": paper_count,
        "entity_types": {item["_id"]: item["count"] for item in entity_types},
        "relationship_types": {item["_id"]: item["count"] for item in relationship_types}
    }


@router.get("/graph/evidence-analysis")
async def get_evidence_analysis(entity_name: str, user: User = Depends(get_current_user)):
    """Get evidence scoring and contradiction detection for an entity."""
    entity = await db.entities.find_one({"name": entity_name.lower()}, {"_id": 0})
    if not entity:
        raise HTTPException(status_code=404, detail="Entity not found")

    papers = []
    for pid in entity.get("paper_ids", [])[:20]:
        paper = await db.papers.find_one({"paper_id": pid}, {"_id": 0, "paper_id": 1, "title": 1,
            "evidence_score": 1, "entities": 1, "source": 1, "authors": 1})
        if paper:
            papers.append(paper)

    papers.sort(key=lambda p: p.get("evidence_score", 0), reverse=True)

    all_rels = await db.relationships.find(
        {"$or": [{"source_name": entity_name.lower()}, {"target_name": entity_name.lower()}]}, {"_id": 0}
    ).to_list(100)

    contradictions = []
    for paper in papers:
        c = detect_contradictions(paper.get("entities", {}), all_rels)
        if c:
            contradictions.extend([{**ci, "paper_id": paper["paper_id"], "paper_title": paper["title"]} for ci in c])

    avg_score = sum(p.get("evidence_score", 0) for p in papers) / max(len(papers), 1)

    return {
        "entity": entity, "papers": papers, "contradictions": contradictions,
        "average_evidence_score": round(avg_score, 2),
        "evidence_distribution": {
            "strong": len([p for p in papers if (p.get("evidence_score") or 0) >= 0.7]),
            "moderate": len([p for p in papers if 0.4 <= (p.get("evidence_score") or 0) < 0.7]),
            "weak": len([p for p in papers if (p.get("evidence_score") or 0) < 0.4])
        }
    }


# ====================== TRENDS ======================

@router.get("/trends/overview")
async def get_trends_overview(user: User = Depends(get_current_user)):
    top_entities = await db.entities.aggregate([
        {"$match": {"paper_ids": {"$exists": True, "$ne": []}}},
        {"$project": {"_id": 0, "name": 1, "entity_type": 1, "paper_count": {"$size": "$paper_ids"}}},
        {"$sort": {"paper_count": -1}}, {"$limit": 20}
    ]).to_list(20)

    entities_by_type = {}
    for etype in ["drugs", "diseases", "genes", "biomarkers"]:
        entities_by_type[etype] = await db.entities.aggregate([
            {"$match": {"entity_type": etype, "paper_ids": {"$exists": True, "$ne": []}}},
            {"$project": {"_id": 0, "name": 1, "entity_type": 1, "paper_count": {"$size": "$paper_ids"}}},
            {"$sort": {"paper_count": -1}}, {"$limit": 10}
        ]).to_list(10)

    hot_relationships = await db.relationships.aggregate([
        {"$sort": {"evidence_count": -1}}, {"$limit": 15}, {"$project": {"_id": 0}}
    ]).to_list(15)

    papers_by_source = await db.papers.aggregate([
        {"$group": {"_id": "$source", "count": {"$sum": 1}}}, {"$sort": {"count": -1}}
    ]).to_list(10)

    thirty_days_ago = (datetime.now(timezone.utc) - timedelta(days=30)).isoformat()
    recent_papers = await db.papers.find(
        {"created_at": {"$gte": thirty_days_ago}},
        {"_id": 0, "paper_id": 1, "title": 1, "source": 1, "publication_date": 1, "entities": 1}
    ).sort("created_at", -1).to_list(20)

    recent_entity_counts = {}
    for paper in recent_papers:
        for entity_type, entities in paper.get("entities", {}).items():
            for entity in entities:
                key = f"{entity_type}:{entity}"
                recent_entity_counts[key] = recent_entity_counts.get(key, 0) + 1
    trending_topics = sorted(
        [{"name": k.split(":")[1], "type": k.split(":")[0], "count": v} for k, v in recent_entity_counts.items()],
        key=lambda x: x["count"], reverse=True
    )[:15]

    year_pipeline = [
        {"$match": {"publication_date": {"$exists": True, "$nin": [None, ""]}}},
        {"$group": {"_id": "$publication_date", "count": {"$sum": 1}}},
        {"$sort": {"_id": -1}}, {"$limit": 10}
    ]
    papers_by_year = await db.papers.aggregate(year_pipeline).to_list(10)

    return {
        "top_entities": top_entities, "entities_by_type": entities_by_type,
        "hot_relationships": hot_relationships,
        "papers_by_source": {item["_id"]: item["count"] for item in papers_by_source},
        "recent_papers": recent_papers, "trending_topics": trending_topics,
        "papers_by_year": [{**p, "_id": None} for p in papers_by_year]
    }


@router.get("/trends/entity/{entity_type}")
async def get_entity_trends(entity_type: str, user: User = Depends(get_current_user)):
    valid_types = ["drugs", "diseases", "genes", "biomarkers", "outcomes"]
    if entity_type not in valid_types:
        raise HTTPException(status_code=400, detail="Invalid entity type")
    entities = await db.entities.aggregate([
        {"$match": {"entity_type": entity_type, "paper_ids": {"$exists": True, "$ne": []}}},
        {"$project": {"_id": 0, "name": 1, "entity_type": 1, "paper_count": {"$size": "$paper_ids"}, "paper_ids": 1}},
        {"$sort": {"paper_count": -1}}, {"$limit": 50}
    ]).to_list(50)
    top_names = [e["name"] for e in entities[:10]]
    relationships = await db.relationships.find(
        {"$or": [{"source_name": {"$in": top_names}}, {"target_name": {"$in": top_names}}]}, {"_id": 0}
    ).to_list(100)
    co_occurrence = {}
    for rel in relationships:
        src, tgt = rel["source_name"], rel["target_name"]
        key = f"{src}|{tgt}" if src < tgt else f"{tgt}|{src}"
        co_occurrence[key] = co_occurrence.get(key, 0) + rel.get("evidence_count", 1)
    top_co = sorted([{"pair": k.split("|"), "count": v} for k, v in co_occurrence.items()],
        key=lambda x: x["count"], reverse=True)[:20]
    return {"entity_type": entity_type, "entities": entities, "relationships": relationships,
        "co_occurrences": top_co, "total_count": len(entities)}


@router.get("/trends/emerging")
async def get_emerging_research(user: User = Depends(get_current_user)):
    seven_days_ago = (datetime.now(timezone.utc) - timedelta(days=7)).isoformat()
    recent_papers = await db.papers.find({"created_at": {"$gte": seven_days_ago}}, {"_id": 0}).to_list(100)
    if not recent_papers:
        recent_papers = await db.papers.find({}, {"_id": 0}).limit(50).to_list(50)

    entity_freq = {"drugs": {}, "diseases": {}, "genes": {}, "biomarkers": {}}
    relationship_freq = {}
    for paper in recent_papers:
        for etype, ents in paper.get("entities", {}).items():
            if etype in entity_freq:
                for e in ents:
                    entity_freq[etype][e] = entity_freq[etype].get(e, 0) + 1
        for rel in paper.get("relationships", []):
            rk = f"{rel.get('source','')}|{rel.get('relationship','')}|{rel.get('target','')}"
            relationship_freq[rk] = relationship_freq.get(rk, 0) + 1

    emerging = {}
    for etype, freq in entity_freq.items():
        sorted_e = sorted(freq.items(), key=lambda x: x[1], reverse=True)[:10]
        emerging[etype] = [{"name": n, "count": c} for n, c in sorted_e]

    sorted_rels = sorted(relationship_freq.items(), key=lambda x: x[1], reverse=True)[:10]
    emerging_rels = []
    for rk, c in sorted_rels:
        parts = rk.split("|")
        if len(parts) == 3:
            emerging_rels.append({"source": parts[0], "relationship": parts[1], "target": parts[2], "count": c})

    hot_areas = []
    for disease, dc in list(entity_freq.get("diseases", {}).items())[:5]:
        for drug, drc in list(entity_freq.get("drugs", {}).items())[:5]:
            hot_areas.append({"disease": disease, "drug": drug, "combined_score": dc + drc})
    hot_areas = sorted(hot_areas, key=lambda x: x["combined_score"], reverse=True)[:10]

    return {"emerging_entities": emerging, "emerging_relationships": emerging_rels,
        "hot_research_areas": hot_areas, "papers_analyzed": len(recent_papers)}


@router.get("/trends/timeline")
async def get_research_timeline(entity_name: Optional[str] = None, user: User = Depends(get_current_user)):
    if entity_name:
        entity = await db.entities.find_one({"name": entity_name.lower()}, {"_id": 0})
        if entity and entity.get("paper_ids"):
            papers = await db.papers.find({"paper_id": {"$in": entity["paper_ids"]}},
                {"_id": 0, "paper_id": 1, "title": 1, "publication_date": 1, "source": 1}).to_list(100)
        else:
            papers = []
    else:
        papers = await db.papers.find({},
            {"_id": 0, "paper_id": 1, "title": 1, "publication_date": 1, "source": 1}).to_list(500)

    by_year = {}
    for paper in papers:
        year = str(paper.get("publication_date", "Unknown"))[:4] if paper.get("publication_date") and len(str(paper["publication_date"])) >= 4 else "Unknown"
        if year not in by_year:
            by_year[year] = {"count": 0, "sources": {}}
        by_year[year]["count"] += 1
        source = paper.get("source", "unknown")
        by_year[year]["sources"][source] = by_year[year]["sources"].get(source, 0) + 1

    timeline = [{"year": y, "count": d["count"], "sources": d["sources"]}
        for y, d in sorted(by_year.items(), key=lambda x: x[0], reverse=True) if y != "Unknown"]
    return {"timeline": timeline, "total_papers": len(papers), "entity_filter": entity_name}


@router.post("/search/semantic")
async def semantic_search(req: dict, user: User = Depends(get_current_user)):
    from db import get_paper_collection
    collection = get_paper_collection()
    query = req.get("query", "")
    max_results = req.get("max_results", 20)
    try:
        results = collection.query(query_texts=[query], n_results=max_results)
    except Exception as e:
        return {"papers": [], "error": str(e)}
    papers = []
    if results and results.get("ids"):
        distances = results.get("distances", [[]])[0]
        for i, paper_id in enumerate(results["ids"][0]):
            paper_doc = await db.papers.find_one({"paper_id": paper_id}, {"_id": 0})
            if paper_doc:
                paper_doc["relevance_score"] = 1 - (distances[i] if i < len(distances) else 0)
                papers.append(paper_doc)
    return {"papers": papers, "query": query, "total": len(papers)}
