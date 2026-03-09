from fastapi import APIRouter, HTTPException, Depends, Query, BackgroundTasks
from models.schemas import User, IngestRequest, SavePaperRequest, PDFUploadRequest
from routes.auth import get_current_user
from services.ingestion import fetch_pubmed_papers, fetch_pmc_papers, fetch_biorxiv_papers, fetch_clinicaltrials
from services.nlp import extract_entities, extract_relationships, compute_evidence_score
from services.pdf_parser import parse_pdf_from_url
from db import db, get_paper_collection
import uuid
import gc
import asyncio
import logging
from typing import Optional
from datetime import datetime, timezone

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api")

SPECIALIZED_TOPICS = [
    "immunotherapy checkpoint inhibitors", "CAR-T cell therapy", "targeted therapy EGFR",
    "liquid biopsy cancer", "neurodegeneration biomarkers", "Parkinson disease treatment",
    "multiple sclerosis DMT", "stroke thrombolysis", "heart failure treatment",
    "atrial fibrillation ablation", "coronary intervention PCI", "antimicrobial resistance",
    "viral hepatitis treatment", "tuberculosis MDR", "gene therapy AAV",
    "RNA therapeutics", "pharmacogenomics", "obesity GLP-1", "NASH liver disease",
    "rare metabolic disorders", "autoimmune biologics", "transplant rejection",
    "COPD exacerbation", "pulmonary fibrosis", "depression treatment resistant",
    "schizophrenia antipsychotic"
]

# Comprehensive queries for one-time full data ingestion covering all major medical domains
COMPREHENSIVE_QUERIES = [
    # Oncology
    "cancer immunotherapy", "CRISPR gene therapy", "tumor microenvironment",
    "BRCA1 BRCA2 breast cancer", "non-small cell lung cancer treatment",
    "melanoma checkpoint inhibitor", "pancreatic cancer biomarkers",
    "CAR-T cell therapy leukemia", "prostate cancer PSMA", "colorectal cancer screening",
    "glioblastoma treatment", "ovarian cancer PARP inhibitor",
    # Neurology
    "Alzheimer disease amyloid", "Parkinson disease alpha-synuclein",
    "multiple sclerosis relapsing", "epilepsy treatment refractory",
    "ALS motor neuron disease", "migraine CGRP antibody",
    "traumatic brain injury", "dementia frontotemporal",
    # Cardiology
    "cardiovascular disease prevention", "heart failure SGLT2",
    "atrial fibrillation anticoagulation", "myocardial infarction reperfusion",
    "hypertension resistant treatment", "aortic stenosis TAVR",
    "pulmonary arterial hypertension", "cardiac arrest resuscitation",
    # Infectious Disease
    "COVID-19 treatment long COVID", "antimicrobial resistance MRSA",
    "HIV antiretroviral therapy", "tuberculosis drug resistant",
    "malaria vaccine", "hepatitis C treatment DAA",
    "influenza antiviral", "sepsis management",
    # Metabolic & Endocrine
    "diabetes mellitus type 2 GLP-1", "obesity pharmacotherapy",
    "NASH nonalcoholic steatohepatitis", "thyroid cancer treatment",
    "osteoporosis bisphosphonate", "metabolic syndrome insulin resistance",
    # Genetics & Genomics
    "pharmacogenomics precision medicine", "rare disease gene therapy",
    "whole genome sequencing", "epigenetics cancer methylation",
    "RNA therapeutics antisense", "liquid biopsy circulating tumor DNA",
    # Respiratory
    "COPD exacerbation management", "asthma biologics",
    "pulmonary fibrosis antifibrotic", "lung transplant rejection",
    # Immunology & Rheumatology
    "rheumatoid arthritis biologic", "lupus systemic treatment",
    "inflammatory bowel disease biologic", "psoriasis treatment biologic",
    # Psychiatry
    "depression treatment resistant", "schizophrenia antipsychotic",
    "anxiety disorder treatment", "PTSD psychotherapy",
    # Clinical Trials & Methodology
    "randomized controlled trial methodology", "clinical trial adaptive design",
    "biomarker validation diagnostic", "machine learning diagnosis medical imaging",
    # Emerging & Cross-cutting
    "microbiome gut brain axis", "stem cell regenerative medicine",
    "nanomedicine drug delivery", "telemedicine remote monitoring",
    "artificial intelligence radiology", "surgical robotics outcomes",
]


async def process_and_store_paper(paper_data: dict) -> Optional[str]:
    existing = await db.papers.find_one({"source": paper_data["source"], "external_id": paper_data["external_id"]}, {"_id": 0})
    if existing:
        return None

    text = f"{paper_data['title']} {paper_data['abstract']}"
    entities = extract_entities(text)
    relationships = extract_relationships(entities)

    paper = {
        "paper_id": f"paper_{uuid.uuid4().hex[:12]}",
        "source": paper_data["source"], "external_id": paper_data["external_id"],
        "title": paper_data["title"], "authors": paper_data["authors"],
        "abstract": paper_data["abstract"], "journal": paper_data.get("journal"),
        "publication_date": paper_data.get("publication_date"),
        "doi": paper_data.get("doi"), "url": paper_data.get("url"),
        "keywords": paper_data.get("keywords", []),
        "entities": entities, "relationships": relationships,
        "evidence_score": compute_evidence_score({**paper_data, "entities": entities}),
        "embedded": False,
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    await db.papers.insert_one(paper)

    for entity_type, entity_list in entities.items():
        for entity_name in entity_list:
            await db.entities.update_one(
                {"name": entity_name.lower(), "entity_type": entity_type},
                {"$setOnInsert": {"entity_id": f"entity_{uuid.uuid4().hex[:12]}", "name": entity_name.lower(),
                    "entity_type": entity_type, "aliases": [], "created_at": datetime.now(timezone.utc).isoformat()},
                 "$addToSet": {"paper_ids": paper["paper_id"]}},
                upsert=True
            )
    for rel in relationships:
        await db.relationships.update_one(
            {"source_name": rel["source"].lower(), "relationship_type": rel["relationship"], "target_name": rel["target"].lower()},
            {"$setOnInsert": {"relationship_id": f"rel_{uuid.uuid4().hex[:12]}", "source_name": rel["source"].lower(),
                "source_type": rel["source_type"], "relationship_type": rel["relationship"],
                "target_name": rel["target"].lower(), "target_type": rel["target_type"],
                "created_at": datetime.now(timezone.utc).isoformat()},
             "$addToSet": {"paper_ids": paper["paper_id"]}, "$inc": {"evidence_count": 1}},
            upsert=True
        )
    return paper["paper_id"]


async def embed_papers_batch():
    collection = get_paper_collection()
    papers = await db.papers.find({"embedded": False}, {"_id": 0}).to_list(500)
    if not papers:
        return 0
    documents, metadatas, ids = [], [], []
    for paper in papers:
        documents.append(f"{paper['title']}\n\n{paper['abstract']}")
        metadatas.append({"paper_id": paper["paper_id"], "source": paper["source"], "title": paper["title"][:200],
            "publication_date": paper.get("publication_date", "")})
        ids.append(paper["paper_id"])
    for i in range(0, len(documents), 100):
        collection.add(documents=documents[i:i+100], metadatas=metadatas[i:i+100], ids=ids[i:i+100])
    await db.papers.update_many({"paper_id": {"$in": [p["paper_id"] for p in papers]}}, {"$set": {"embedded": True}})
    return len(papers)


# ====================== PIPELINE STATUS ======================
ingestion_status = {
    "running": False, "progress": 0, "total_queries": 0, "current_query": "",
    "results": {}, "started_at": None, "completed_at": None, "error": None
}

async def _run_background_ingestion(queries: list, batch_size: int = 20):
    global ingestion_status
    ingestion_status.update({
        "running": True, "progress": 0, "total_queries": len(queries), "current_query": "",
        "results": {"pubmed": {"found": 0, "ingested": 0}, "pmc": {"found": 0, "ingested": 0},
            "biorxiv": {"found": 0, "ingested": 0}, "medrxiv": {"found": 0, "ingested": 0},
            "clinicaltrials": {"found": 0, "ingested": 0}},
        "started_at": datetime.now(timezone.utc).isoformat(), "completed_at": None, "error": None
    })
    try:
        for idx, query in enumerate(queries):
            ingestion_status["current_query"] = query
            ingestion_status["progress"] = idx
            for source_name, fetcher in [
                ("pubmed", lambda q: fetch_pubmed_papers(q, batch_size)),
                ("pmc", lambda q: fetch_pmc_papers(q, batch_size)),
                ("biorxiv", lambda q: fetch_biorxiv_papers(q, batch_size, "biorxiv")),
                ("medrxiv", lambda q: fetch_biorxiv_papers(q, batch_size, "medrxiv")),
                ("clinicaltrials", lambda q: fetch_clinicaltrials(q, min(batch_size, 15)))
            ]:
                try:
                    papers = await fetcher(query)
                    ingestion_status["results"][source_name]["found"] += len(papers)
                    for paper in papers:
                        if await process_and_store_paper(paper):
                            ingestion_status["results"][source_name]["ingested"] += 1
                except Exception as e:
                    logger.error(f"Ingestion [{source_name}] '{query}': {e}")
            if idx % 3 == 0:
                gc.collect()
            await asyncio.sleep(0.5)
        await embed_papers_batch()
        ingestion_status["progress"] = len(queries)
        ingestion_status["completed_at"] = datetime.now(timezone.utc).isoformat()
    except Exception as e:
        ingestion_status["error"] = str(e)
    finally:
        ingestion_status["running"] = False
        gc.collect()


@router.post("/pipeline/ingest-all")
async def ingest_all_sources(background_tasks: BackgroundTasks, user: User = Depends(get_current_user)):
    if ingestion_status["running"]:
        return {"message": "Ingestion already running", "status": ingestion_status}
    queries = ["cancer immunotherapy", "CRISPR gene therapy", "COVID-19 treatment",
        "diabetes mellitus", "cardiovascular disease", "Alzheimer disease", "machine learning diagnosis"]
    background_tasks.add_task(_run_background_ingestion, queries, 20)
    return {"message": "Background ingestion started", "queries": queries, "status": "running"}


@router.post("/pipeline/ingest-comprehensive")
async def ingest_comprehensive(background_tasks: BackgroundTasks, user: User = Depends(get_current_user)):
    """One-time comprehensive ingestion across ALL medical domains.
    Uses 70+ queries x 5 sources x 50 papers per query = up to ~17,500 papers."""
    if ingestion_status["running"]:
        return {"message": "Ingestion already running", "status": ingestion_status}
    background_tasks.add_task(_run_background_ingestion, COMPREHENSIVE_QUERIES, 50)
    return {
        "message": f"Comprehensive ingestion started ({len(COMPREHENSIVE_QUERIES)} queries x 5 sources x 50 papers)",
        "total_queries": len(COMPREHENSIVE_QUERIES),
        "status": "running"
    }


@router.get("/pipeline/status")
async def get_pipeline_status(user: User = Depends(get_current_user)):
    total_ingested = sum(r["ingested"] for r in ingestion_status.get("results", {}).values())
    total_found = sum(r["found"] for r in ingestion_status.get("results", {}).values())
    return {**ingestion_status, "total_ingested": total_ingested, "total_found": total_found}


@router.post("/pipeline/ingest-specialized")
async def ingest_specialized(background_tasks: BackgroundTasks, user: User = Depends(get_current_user)):
    if ingestion_status["running"]:
        return {"message": "Ingestion already running", "status": ingestion_status}
    topics = SPECIALIZED_TOPICS[:15]

    async def _run():
        global ingestion_status
        ingestion_status.update({"running": True, "progress": 0, "total_queries": len(topics),
            "results": {"pubmed": {"found": 0, "ingested": 0}},
            "started_at": datetime.now(timezone.utc).isoformat(), "completed_at": None, "error": None})
        try:
            for idx, topic in enumerate(topics):
                ingestion_status["current_query"] = topic
                ingestion_status["progress"] = idx
                try:
                    papers = await fetch_pubmed_papers(topic, 25)
                    ingestion_status["results"]["pubmed"]["found"] += len(papers)
                    for paper in papers:
                        if await process_and_store_paper(paper):
                            ingestion_status["results"]["pubmed"]["ingested"] += 1
                except Exception as e:
                    logger.error(f"Topic '{topic}': {e}")
                if idx % 3 == 0:
                    gc.collect()
                await asyncio.sleep(0.5)
            await embed_papers_batch()
            ingestion_status["progress"] = len(topics)
            ingestion_status["completed_at"] = datetime.now(timezone.utc).isoformat()
        except Exception as e:
            ingestion_status["error"] = str(e)
        finally:
            ingestion_status["running"] = False

    background_tasks.add_task(_run)
    return {"message": f"Specialized ingestion started ({len(topics)} topics)", "status": "running"}


@router.post("/papers/ingest")
async def ingest_papers(req: IngestRequest, user: User = Depends(get_current_user)):
    fetchers = {
        "pubmed": lambda: fetch_pubmed_papers(req.query, req.max_results),
        "biorxiv": lambda: fetch_biorxiv_papers(req.query, req.max_results, "biorxiv"),
        "medrxiv": lambda: fetch_biorxiv_papers(req.query, req.max_results, "medrxiv"),
        "pmc": lambda: fetch_pmc_papers(req.query, req.max_results),
        "clinicaltrials": lambda: fetch_clinicaltrials(req.query, req.max_results)
    }
    fetcher = fetchers.get(req.source)
    if not fetcher:
        raise HTTPException(status_code=400, detail=f"Unknown source: {req.source}")
    papers = await fetcher()
    ingested = 0
    for paper_data in papers:
        if await process_and_store_paper(paper_data):
            ingested += 1
    # Embed newly ingested papers into ChromaDB
    embedded = 0
    if ingested > 0:
        embedded = await embed_papers_batch()
    return {"message": f"Ingested {ingested} papers", "total_found": len(papers), "ingested": ingested, "embedded": embedded}


@router.post("/papers/embed")
async def embed_papers(user: User = Depends(get_current_user)):
    count = await embed_papers_batch()
    return {"message": f"Embedded {count} papers", "embedded": count}


@router.get("/papers")
async def get_papers(page: int = Query(1, ge=1), limit: int = Query(20, ge=1, le=100),
                     source: Optional[str] = None, user: User = Depends(get_current_user)):
    query = {"source": source} if source else {}
    total = await db.papers.count_documents(query)
    papers = await db.papers.find(query, {"_id": 0}).skip((page-1)*limit).limit(limit).to_list(limit)
    return {"papers": papers, "total": total, "page": page, "limit": limit, "total_pages": (total+limit-1)//limit}


@router.get("/papers/{paper_id}")
async def get_paper(paper_id: str, user: User = Depends(get_current_user)):
    paper = await db.papers.find_one({"paper_id": paper_id}, {"_id": 0})
    if not paper:
        raise HTTPException(status_code=404, detail="Paper not found")
    return paper


@router.post("/papers/save")
async def save_paper(req: SavePaperRequest, user: User = Depends(get_current_user)):
    paper = await db.papers.find_one({"paper_id": req.paper_id}, {"_id": 0})
    if not paper:
        raise HTTPException(status_code=404, detail="Paper not found")
    existing = await db.saved_papers.find_one({"user_id": user.user_id, "paper_id": req.paper_id}, {"_id": 0})
    if existing:
        await db.saved_papers.update_one({"saved_id": existing["saved_id"]}, {"$set": {"notes": req.notes, "tags": req.tags}})
        return {"message": "Paper updated", "saved_id": existing["saved_id"]}
    saved = {"saved_id": f"saved_{uuid.uuid4().hex[:12]}", "user_id": user.user_id,
        "paper_id": req.paper_id, "notes": req.notes, "tags": req.tags,
        "created_at": datetime.now(timezone.utc).isoformat()}
    await db.saved_papers.insert_one(saved)
    return {"message": "Paper saved", "saved_id": saved["saved_id"]}


@router.get("/papers/saved/list")
async def get_saved_papers(user: User = Depends(get_current_user)):
    saved = await db.saved_papers.find({"user_id": user.user_id}, {"_id": 0}).to_list(100)
    papers = []
    for s in saved:
        paper = await db.papers.find_one({"paper_id": s["paper_id"]}, {"_id": 0})
        if paper:
            paper["saved_info"] = s
            papers.append(paper)
    return {"papers": papers, "total": len(papers)}


@router.delete("/papers/saved/{saved_id}")
async def remove_saved_paper(saved_id: str, user: User = Depends(get_current_user)):
    result = await db.saved_papers.delete_one({"saved_id": saved_id, "user_id": user.user_id})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Saved paper not found")
    return {"message": "Paper removed"}


@router.post("/pdf/parse")
async def parse_pdf(req: PDFUploadRequest, user: User = Depends(get_current_user)):
    parsed = await parse_pdf_from_url(req.url)
    if req.title:
        parsed["title"] = req.title
    text = f"{parsed.get('title', '')} {parsed.get('abstract', '')}"
    if text.strip():
        parsed["entities"] = extract_entities(text)
    return {"status": "parsed", "url": req.url, "content": parsed}


@router.get("/topics/available")
async def get_available_topics():
    return {"topics": SPECIALIZED_TOPICS, "categories": {
        "oncology": SPECIALIZED_TOPICS[0:4], "neurology": SPECIALIZED_TOPICS[4:8],
        "cardiology": SPECIALIZED_TOPICS[8:11], "infectious": SPECIALIZED_TOPICS[11:14],
        "genetics": SPECIALIZED_TOPICS[14:17], "metabolic": SPECIALIZED_TOPICS[17:20],
        "immunology": SPECIALIZED_TOPICS[20:22], "respiratory": SPECIALIZED_TOPICS[22:24],
        "psychiatry": SPECIALIZED_TOPICS[24:26]
    }}
