from fastapi import FastAPI, APIRouter, HTTPException, Depends, Response, Request, Query, BackgroundTasks
from fastapi.responses import StreamingResponse
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field, ConfigDict
from typing import List, Optional, Dict, Any
import uuid
from datetime import datetime, timezone, timedelta
import httpx
import asyncio
import json
import re
import gc

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# ChromaDB
import chromadb
from chromadb.config import Settings

chroma_client = chromadb.PersistentClient(path="/app/backend/chroma_db")

# LLM Integration
from emergentintegrations.llm.chat import LlmChat, UserMessage

app = FastAPI()
api_router = APIRouter(prefix="/api")

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# ====================== MODELS ======================

class User(BaseModel):
    model_config = ConfigDict(extra="ignore")
    user_id: str
    email: str
    name: str
    picture: Optional[str] = None
    preferred_model: str = "gpt-5.2"
    preferred_provider: str = "openai"
    theme: str = "light"
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class UserSession(BaseModel):
    model_config = ConfigDict(extra="ignore")
    session_id: str
    user_id: str
    session_token: str
    expires_at: datetime
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class Paper(BaseModel):
    model_config = ConfigDict(extra="ignore")
    paper_id: str
    source: str  # pubmed, biorxiv, medrxiv
    external_id: str  # PMID or DOI
    title: str
    authors: List[str] = []
    abstract: str = ""
    journal: Optional[str] = None
    publication_date: Optional[str] = None
    doi: Optional[str] = None
    url: Optional[str] = None
    keywords: List[str] = []
    entities: Dict[str, List[str]] = Field(default_factory=dict)  # drugs, diseases, genes, biomarkers
    relationships: List[Dict[str, str]] = []
    embedded: bool = False
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class Entity(BaseModel):
    model_config = ConfigDict(extra="ignore")
    entity_id: str
    name: str
    entity_type: str  # drug, disease, gene, biomarker, outcome
    aliases: List[str] = []
    paper_ids: List[str] = []
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class Relationship(BaseModel):
    model_config = ConfigDict(extra="ignore")
    relationship_id: str
    source_entity_id: str
    source_name: str
    source_type: str
    relationship_type: str  # treats, associated_with, predicts, causes
    target_entity_id: str
    target_name: str
    target_type: str
    paper_ids: List[str] = []
    evidence_count: int = 1
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class ChatMessage(BaseModel):
    model_config = ConfigDict(extra="ignore")
    message_id: str
    session_id: str
    user_id: str
    role: str  # user, assistant
    content: str
    citations: List[Dict[str, Any]] = []
    model_used: Optional[str] = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class SavedPaper(BaseModel):
    model_config = ConfigDict(extra="ignore")
    saved_id: str
    user_id: str
    paper_id: str
    notes: str = ""
    tags: List[str] = []
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

# ====================== REQUEST/RESPONSE MODELS ======================

class SessionRequest(BaseModel):
    session_id: str

class ChatRequest(BaseModel):
    message: str
    session_id: str
    model: str = "gpt-5.2"
    provider: str = "openai"

class SearchRequest(BaseModel):
    query: str
    sources: List[str] = ["pubmed", "biorxiv", "medrxiv"]
    max_results: int = 20

class IngestRequest(BaseModel):
    query: str
    source: str = "pubmed"
    max_results: int = 50

class SavePaperRequest(BaseModel):
    paper_id: str
    notes: str = ""
    tags: List[str] = []

class UpdatePreferencesRequest(BaseModel):
    preferred_model: Optional[str] = None
    preferred_provider: Optional[str] = None
    theme: Optional[str] = None

class GraphQueryRequest(BaseModel):
    entity_name: str
    entity_type: Optional[str] = None
    depth: int = 2

# ====================== NEW MODELS FOR ALERTS & PDF ======================

class ResearchAlert(BaseModel):
    model_config = ConfigDict(extra="ignore")
    alert_id: str
    user_id: str
    name: str
    query: str
    sources: List[str] = ["pubmed", "pmc", "biorxiv", "medrxiv"]
    frequency: str = "daily"  # daily, weekly
    entity_filters: Dict[str, List[str]] = Field(default_factory=dict)
    enabled: bool = True
    last_run: Optional[datetime] = None
    matches_count: int = 0
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class AlertMatch(BaseModel):
    model_config = ConfigDict(extra="ignore")
    match_id: str
    alert_id: str
    paper_id: str
    matched_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    seen: bool = False

class CreateAlertRequest(BaseModel):
    name: str
    query: str
    sources: List[str] = ["pubmed", "pmc", "biorxiv", "medrxiv"]
    frequency: str = "daily"
    entity_filters: Dict[str, List[str]] = Field(default_factory=dict)

class PDFUploadRequest(BaseModel):
    url: str
    title: Optional[str] = None

# Specialized medical topics for comprehensive ingestion
SPECIALIZED_TOPICS = [
    # Oncology
    "immunotherapy checkpoint inhibitors",
    "CAR-T cell therapy",
    "targeted therapy EGFR",
    "liquid biopsy cancer",
    # Neurology
    "neurodegeneration biomarkers",
    "Parkinson disease treatment",
    "multiple sclerosis DMT",
    "stroke thrombolysis",
    # Cardiology  
    "heart failure treatment",
    "atrial fibrillation ablation",
    "coronary intervention PCI",
    # Infectious Disease
    "antimicrobial resistance",
    "viral hepatitis treatment",
    "tuberculosis MDR",
    # Genetics
    "gene therapy AAV",
    "RNA therapeutics",
    "pharmacogenomics",
    # Metabolic
    "obesity GLP-1",
    "NASH liver disease",
    "rare metabolic disorders",
    # Immunology
    "autoimmune biologics",
    "transplant rejection",
    # Respiratory
    "COPD exacerbation",
    "pulmonary fibrosis",
    # Psychiatry
    "depression treatment resistant",
    "schizophrenia antipsychotic"
]

# ====================== AUTH HELPERS ======================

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

# ====================== AUTH ENDPOINTS ======================

@api_router.post("/auth/session")
async def create_session(request: SessionRequest, response: Response):
    """Exchange Emergent session_id for user session"""
    # REMINDER: DO NOT HARDCODE THE URL, OR ADD ANY FALLBACKS OR REDIRECT URLS, THIS BREAKS THE AUTH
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
        await db.users.update_one(
            {"user_id": user_id},
            {"$set": {"name": user_data["name"], "picture": user_data.get("picture")}}
        )
    else:
        new_user = {
            "user_id": user_id,
            "email": user_data["email"],
            "name": user_data["name"],
            "picture": user_data.get("picture"),
            "preferred_model": "gpt-5.2",
            "preferred_provider": "openai",
            "theme": "light",
            "created_at": datetime.now(timezone.utc).isoformat()
        }
        await db.users.insert_one(new_user)
    
    session_token = f"sess_{uuid.uuid4().hex}"
    expires_at = datetime.now(timezone.utc) + timedelta(days=7)
    
    await db.user_sessions.insert_one({
        "session_id": str(uuid.uuid4()),
        "user_id": user_id,
        "session_token": session_token,
        "expires_at": expires_at.isoformat(),
        "created_at": datetime.now(timezone.utc).isoformat()
    })
    
    response.set_cookie(
        key="session_token",
        value=session_token,
        httponly=True,
        secure=True,
        samesite="none",
        path="/",
        max_age=7 * 24 * 60 * 60
    )
    
    user_doc = await db.users.find_one({"user_id": user_id}, {"_id": 0})
    return user_doc

@api_router.get("/auth/me")
async def get_me(user: User = Depends(get_current_user)):
    return user.model_dump()

@api_router.post("/auth/logout")
async def logout(response: Response, user: User = Depends(get_current_user)):
    await db.user_sessions.delete_many({"user_id": user.user_id})
    response.delete_cookie(key="session_token", path="/")
    return {"message": "Logged out"}

@api_router.put("/auth/preferences")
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
    
    user_doc = await db.users.find_one({"user_id": user.user_id}, {"_id": 0})
    return user_doc

# ====================== PAPER INGESTION ======================

async def fetch_pubmed_papers(query: str, max_results: int = 50) -> List[Dict]:
    """Fetch papers from PubMed E-utilities API"""
    papers = []
    base_url = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils"
    
    async with httpx.AsyncClient(timeout=30.0) as http_client:
        # Search for PMIDs
        search_url = f"{base_url}/esearch.fcgi"
        search_params = {
            "db": "pubmed",
            "term": query,
            "retmax": max_results,
            "retmode": "json"
        }
        
        search_resp = await http_client.get(search_url, params=search_params)
        if search_resp.status_code != 200:
            logger.error(f"PubMed search failed: {search_resp.status_code}")
            return papers
        
        search_data = search_resp.json()
        pmids = search_data.get("esearchresult", {}).get("idlist", [])
        
        if not pmids:
            return papers
        
        # Fetch paper details
        fetch_url = f"{base_url}/efetch.fcgi"
        fetch_params = {
            "db": "pubmed",
            "id": ",".join(pmids),
            "rettype": "abstract",
            "retmode": "xml"
        }
        
        fetch_resp = await http_client.get(fetch_url, params=fetch_params)
        if fetch_resp.status_code != 200:
            return papers
        
        # Parse XML response
        import xml.etree.ElementTree as ET
        try:
            root = ET.fromstring(fetch_resp.text)
            for article in root.findall(".//PubmedArticle"):
                pmid = article.findtext(".//PMID", "")
                title = article.findtext(".//ArticleTitle", "")
                abstract = article.findtext(".//AbstractText", "")
                
                authors = []
                for author in article.findall(".//Author"):
                    lastname = author.findtext("LastName", "")
                    forename = author.findtext("ForeName", "")
                    if lastname:
                        authors.append(f"{forename} {lastname}".strip())
                
                journal = article.findtext(".//Journal/Title", "")
                pub_date = article.findtext(".//PubDate/Year", "")
                
                doi_elem = article.find(".//ArticleId[@IdType='doi']")
                doi = doi_elem.text if doi_elem is not None else None
                
                keywords = [kw.text for kw in article.findall(".//Keyword") if kw.text]
                
                papers.append({
                    "source": "pubmed",
                    "external_id": pmid,
                    "title": title,
                    "authors": authors,
                    "abstract": abstract,
                    "journal": journal,
                    "publication_date": pub_date,
                    "doi": doi,
                    "url": f"https://pubmed.ncbi.nlm.nih.gov/{pmid}/",
                    "keywords": keywords
                })
        except ET.ParseError as e:
            logger.error(f"XML parse error: {e}")
    
    return papers

async def fetch_biorxiv_papers(query: str, max_results: int = 50, server: str = "biorxiv") -> List[Dict]:
    """Fetch preprints from bioRxiv/medRxiv via Europe PMC API"""
    papers = []
    publisher = "bioRxiv" if server == "biorxiv" else "medRxiv"
    search_query = f"({query}) AND SRC:PPR AND PUBLISHER:{publisher}"
    
    async with httpx.AsyncClient(timeout=30.0) as http_client:
        params = {
            "query": search_query,
            "format": "json",
            "pageSize": min(max_results, 100),
            "resultType": "lite"
        }
        resp = await http_client.get(
            "https://www.ebi.ac.uk/europepmc/webservices/rest/search",
            params=params
        )
        
        if resp.status_code != 200:
            logger.warning(f"Europe PMC search failed for {server}: {resp.status_code}")
            return papers
        
        data = resp.json()
        results = data.get("resultList", {}).get("result", [])
        
        for item in results[:max_results]:
            author_str = item.get("authorString", "")
            authors = [a.strip() for a in author_str.split(",")][:10] if author_str else []
            
            papers.append({
                "source": server,
                "external_id": item.get("doi", item.get("id", "")),
                "title": item.get("title", ""),
                "authors": authors,
                "abstract": item.get("abstractText", ""),
                "journal": server,
                "publication_date": item.get("firstPublicationDate", ""),
                "doi": item.get("doi", ""),
                "url": f"https://doi.org/{item.get('doi', '')}" if item.get("doi") else "",
                "keywords": []
            })
    
    return papers

# ====================== LAYER 1: ADDITIONAL DATA SOURCES ======================

async def fetch_pmc_papers(query: str, max_results: int = 50) -> List[Dict]:
    """Layer 1: Fetch full-text papers from PubMed Central"""
    papers = []
    base_url = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils"
    
    async with httpx.AsyncClient(timeout=60.0) as http_client:
        # Search PMC
        search_url = f"{base_url}/esearch.fcgi"
        search_params = {
            "db": "pmc",
            "term": f"{query}[Title/Abstract]",
            "retmax": max_results,
            "retmode": "json"
        }
        
        search_resp = await http_client.get(search_url, params=search_params)
        if search_resp.status_code != 200:
            return papers
        
        search_data = search_resp.json()
        pmcids = search_data.get("esearchresult", {}).get("idlist", [])
        
        if not pmcids:
            return papers
        
        # Fetch summaries
        summary_url = f"{base_url}/esummary.fcgi"
        summary_params = {
            "db": "pmc",
            "id": ",".join(pmcids),
            "retmode": "json"
        }
        
        summary_resp = await http_client.get(summary_url, params=summary_params)
        if summary_resp.status_code != 200:
            return papers
        
        summary_data = summary_resp.json()
        results = summary_data.get("result", {})
        
        for pmcid in pmcids:
            if pmcid in results:
                article = results[pmcid]
                authors = []
                for auth in article.get("authors", []):
                    if auth.get("name"):
                        authors.append(auth["name"])
                
                papers.append({
                    "source": "pmc",
                    "external_id": f"PMC{pmcid}",
                    "title": article.get("title", ""),
                    "authors": authors,
                    "abstract": article.get("source", ""),
                    "journal": article.get("fulljournalname", ""),
                    "publication_date": article.get("pubdate", ""),
                    "doi": article.get("articleids", [{}])[0].get("value", "") if article.get("articleids") else "",
                    "url": f"https://www.ncbi.nlm.nih.gov/pmc/articles/PMC{pmcid}/",
                    "keywords": []
                })
    
    return papers

async def fetch_clinicaltrials(query: str, max_results: int = 50) -> List[Dict]:
    """Layer 1: Fetch clinical trials from ClinicalTrials.gov"""
    papers = []
    base_url = "https://clinicaltrials.gov/api/v2/studies"
    
    async with httpx.AsyncClient(timeout=30.0) as http_client:
        params = {
            "query.term": query,
            "pageSize": max_results,
            "format": "json"
        }
        
        resp = await http_client.get(base_url, params=params)
        if resp.status_code != 200:
            return papers
        
        data = resp.json()
        studies = data.get("studies", [])
        
        for study in studies:
            protocol = study.get("protocolSection", {})
            id_module = protocol.get("identificationModule", {})
            desc_module = protocol.get("descriptionModule", {})
            status_module = protocol.get("statusModule", {})
            
            nct_id = id_module.get("nctId", "")
            title = id_module.get("officialTitle") or id_module.get("briefTitle", "")
            
            papers.append({
                "source": "clinicaltrials",
                "external_id": nct_id,
                "title": title,
                "authors": [],
                "abstract": desc_module.get("briefSummary", ""),
                "journal": "ClinicalTrials.gov",
                "publication_date": status_module.get("studyFirstPostDateStruct", {}).get("date", ""),
                "doi": "",
                "url": f"https://clinicaltrials.gov/study/{nct_id}",
                "keywords": protocol.get("conditionsModule", {}).get("conditions", [])
            })
    
    return papers

# ====================== LAYER 2: ENHANCED INGESTION PIPELINE ======================

async def process_and_store_paper(paper_data: Dict) -> Optional[str]:
    """Layer 2 & 3: Process paper through NLP pipeline and store"""
    # Check if already exists
    existing = await db.papers.find_one({
        "source": paper_data["source"],
        "external_id": paper_data["external_id"]
    }, {"_id": 0})
    
    if existing:
        return None
    
    # Layer 3: Document Processing - NLP + Entity Extraction
    text = f"{paper_data['title']} {paper_data['abstract']}"
    entities = extract_entities(text)
    relationships = extract_relationships(entities)
    
    # Create paper document
    paper = {
        "paper_id": f"paper_{uuid.uuid4().hex[:12]}",
        "source": paper_data["source"],
        "external_id": paper_data["external_id"],
        "title": paper_data["title"],
        "authors": paper_data["authors"],
        "abstract": paper_data["abstract"],
        "journal": paper_data.get("journal"),
        "publication_date": paper_data.get("publication_date"),
        "doi": paper_data.get("doi"),
        "url": paper_data.get("url"),
        "keywords": paper_data.get("keywords", []),
        "entities": entities,
        "relationships": relationships,
        "embedded": False,
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    
    await db.papers.insert_one(paper)
    
    # Layer 4: Update Knowledge Graph
    for entity_type, entity_list in entities.items():
        for entity_name in entity_list:
            await db.entities.update_one(
                {"name": entity_name.lower(), "entity_type": entity_type},
                {
                    "$setOnInsert": {
                        "entity_id": f"entity_{uuid.uuid4().hex[:12]}",
                        "name": entity_name.lower(),
                        "entity_type": entity_type,
                        "aliases": [],
                        "created_at": datetime.now(timezone.utc).isoformat()
                    },
                    "$addToSet": {"paper_ids": paper["paper_id"]}
                },
                upsert=True
            )
    
    # Store relationships
    for rel in relationships:
        await db.relationships.update_one(
            {
                "source_name": rel["source"].lower(),
                "relationship_type": rel["relationship"],
                "target_name": rel["target"].lower()
            },
            {
                "$setOnInsert": {
                    "relationship_id": f"rel_{uuid.uuid4().hex[:12]}",
                    "source_name": rel["source"].lower(),
                    "source_type": rel["source_type"],
                    "relationship_type": rel["relationship"],
                    "target_name": rel["target"].lower(),
                    "target_type": rel["target_type"],
                    "created_at": datetime.now(timezone.utc).isoformat()
                },
                "$addToSet": {"paper_ids": paper["paper_id"]},
                "$inc": {"evidence_count": 1}
            },
            upsert=True
        )
    
    return paper["paper_id"]

# ====================== BACKGROUND INGESTION TRACKER ======================

ingestion_status = {
    "running": False,
    "progress": 0,
    "total_queries": 0,
    "current_query": "",
    "results": {},
    "started_at": None,
    "completed_at": None,
    "error": None
}

async def _run_background_ingestion(queries: List[str], batch_size: int = 10):
    """Memory-safe background ingestion with batching and progress tracking"""
    global ingestion_status
    ingestion_status.update({
        "running": True,
        "progress": 0,
        "total_queries": len(queries),
        "current_query": "",
        "results": {
            "pubmed": {"found": 0, "ingested": 0},
            "pmc": {"found": 0, "ingested": 0},
            "biorxiv": {"found": 0, "ingested": 0},
            "medrxiv": {"found": 0, "ingested": 0},
            "clinicaltrials": {"found": 0, "ingested": 0}
        },
        "started_at": datetime.now(timezone.utc).isoformat(),
        "completed_at": None,
        "error": None
    })
    
    try:
        for idx, query in enumerate(queries):
            ingestion_status["current_query"] = query
            ingestion_status["progress"] = idx
            
            # Process each source with error isolation
            source_configs = [
                ("pubmed", lambda q: fetch_pubmed_papers(q, batch_size)),
                ("pmc", lambda q: fetch_pmc_papers(q, batch_size)),
                ("biorxiv", lambda q: fetch_biorxiv_papers(q, batch_size, "biorxiv")),
                ("medrxiv", lambda q: fetch_biorxiv_papers(q, batch_size, "medrxiv")),
                ("clinicaltrials", lambda q: fetch_clinicaltrials(q, min(batch_size, 15))),
            ]
            
            for source_name, fetcher in source_configs:
                try:
                    papers = await fetcher(query)
                    ingestion_status["results"][source_name]["found"] += len(papers)
                    
                    # Process in small batches to control memory
                    for paper in papers:
                        if await process_and_store_paper(paper):
                            ingestion_status["results"][source_name]["ingested"] += 1
                    
                    del papers
                except Exception as e:
                    logger.error(f"Ingestion error [{source_name}] for '{query}': {e}")
            
            # Periodic garbage collection to prevent memory buildup
            if idx % 3 == 0:
                gc.collect()
            
            # Small delay between queries to avoid rate limiting
            await asyncio.sleep(0.5)
        
        # Batch embed all new papers
        await embed_papers_batch()
        
        ingestion_status["progress"] = len(queries)
        ingestion_status["completed_at"] = datetime.now(timezone.utc).isoformat()
    except Exception as e:
        logger.error(f"Background ingestion failed: {e}")
        ingestion_status["error"] = str(e)
    finally:
        ingestion_status["running"] = False
        gc.collect()

# ====================== BATCH INGESTION ENDPOINT ======================

@api_router.post("/pipeline/ingest-all")
async def ingest_all_sources(background_tasks: BackgroundTasks, user: User = Depends(get_current_user)):
    """Launch background ingestion from all 5 data sources"""
    global ingestion_status
    
    if ingestion_status["running"]:
        return {"message": "Ingestion already running", "status": ingestion_status}
    
    queries = [
        "cancer immunotherapy",
        "CRISPR gene therapy",
        "COVID-19 treatment",
        "diabetes mellitus",
        "cardiovascular disease",
        "Alzheimer disease",
        "machine learning diagnosis"
    ]
    
    background_tasks.add_task(_run_background_ingestion, queries, 20)
    
    return {
        "message": "Background ingestion started for all sources",
        "queries": queries,
        "status": "running"
    }

@api_router.get("/pipeline/status")
async def get_pipeline_status(user: User = Depends(get_current_user)):
    """Get current ingestion pipeline status"""
    total_ingested = sum(r["ingested"] for r in ingestion_status.get("results", {}).values())
    total_found = sum(r["found"] for r in ingestion_status.get("results", {}).values())
    
    return {
        **ingestion_status,
        "total_ingested": total_ingested,
        "total_found": total_found
    }

async def embed_papers_batch():
    """Layer 4: Batch embed papers into ChromaDB"""
    collection = get_paper_collection()
    papers = await db.papers.find({"embedded": False}, {"_id": 0}).to_list(500)
    
    if not papers:
        return 0
    
    documents = []
    metadatas = []
    ids = []
    
    for paper in papers:
        text = f"{paper['title']}\n\n{paper['abstract']}"
        documents.append(text)
        metadatas.append({
            "paper_id": paper["paper_id"],
            "source": paper["source"],
            "title": paper["title"][:200],
            "publication_date": paper.get("publication_date", "")
        })
        ids.append(paper["paper_id"])
    
    # Add in batches of 100
    for i in range(0, len(documents), 100):
        batch_docs = documents[i:i+100]
        batch_meta = metadatas[i:i+100]
        batch_ids = ids[i:i+100]
        
        collection.add(documents=batch_docs, metadatas=batch_meta, ids=batch_ids)
    
    # Mark as embedded
    paper_ids = [p["paper_id"] for p in papers]
    await db.papers.update_many(
        {"paper_id": {"$in": paper_ids}},
        {"$set": {"embedded": True}}
    )
    
    return len(papers)

def extract_entities(text: str) -> Dict[str, List[str]]:
    """Simple entity extraction using pattern matching"""
    entities = {
        "drugs": [],
        "diseases": [],
        "genes": [],
        "biomarkers": [],
        "outcomes": []
    }
    
    text_lower = text.lower()
    
    # Common drug patterns
    drug_patterns = [
        r'\b(pembrolizumab|nivolumab|atezolizumab|durvalumab|ipilimumab)\b',
        r'\b(\w+mab|\w+nib|\w+tide|\w+stat|\w+pril)\b',
        r'\b(aspirin|metformin|insulin|dexamethasone|prednisone)\b'
    ]
    
    # Disease patterns
    disease_patterns = [
        r'\b(cancer|carcinoma|melanoma|leukemia|lymphoma|tumor)\b',
        r'\b(diabetes|hypertension|asthma|covid-19|pneumonia)\b',
        r'\b(alzheimer|parkinson|stroke|infection|inflammation)\b'
    ]
    
    # Gene patterns
    gene_patterns = [
        r'\b(BRCA1|BRCA2|TP53|KRAS|EGFR|HER2|ALK|ROS1)\b',
        r'\b(PD-L1|PD-1|CTLA-4|CD\d+)\b',
        r'\b([A-Z]{2,}\d*[A-Z]*)\b'
    ]
    
    # Biomarker patterns
    biomarker_patterns = [
        r'\b(PSA|CEA|AFP|CA-125|HbA1c)\b',
        r'\b(troponin|creatinine|albumin|hemoglobin)\b'
    ]
    
    # Outcome patterns
    outcome_patterns = [
        r'\b(survival|mortality|response|remission|progression)\b',
        r'\b(efficacy|safety|toxicity|adverse events)\b'
    ]
    
    for pattern in drug_patterns:
        matches = re.findall(pattern, text_lower, re.IGNORECASE)
        entities["drugs"].extend([m for m in matches if m and len(m) > 2])
    
    for pattern in disease_patterns:
        matches = re.findall(pattern, text_lower, re.IGNORECASE)
        entities["diseases"].extend(matches)
    
    for pattern in gene_patterns:
        matches = re.findall(pattern, text, re.IGNORECASE)
        entities["genes"].extend([m for m in matches if m and len(m) > 2 and m.isupper()])
    
    for pattern in biomarker_patterns:
        matches = re.findall(pattern, text, re.IGNORECASE)
        entities["biomarkers"].extend(matches)
    
    for pattern in outcome_patterns:
        matches = re.findall(pattern, text_lower, re.IGNORECASE)
        entities["outcomes"].extend(matches)
    
    # Deduplicate
    for key in entities:
        entities[key] = list(set(entities[key]))[:10]
    
    return entities

def extract_relationships(entities: Dict[str, List[str]]) -> List[Dict[str, str]]:
    """Extract potential relationships between entities"""
    relationships = []
    
    drugs = entities.get("drugs", [])
    diseases = entities.get("diseases", [])
    genes = entities.get("genes", [])
    biomarkers = entities.get("biomarkers", [])
    
    # Drug-Disease relationships
    for drug in drugs:
        for disease in diseases:
            relationships.append({
                "source": drug,
                "source_type": "drug",
                "relationship": "treats",
                "target": disease,
                "target_type": "disease"
            })
    
    # Gene-Disease relationships
    for gene in genes:
        for disease in diseases:
            relationships.append({
                "source": gene,
                "source_type": "gene",
                "relationship": "associated_with",
                "target": disease,
                "target_type": "disease"
            })
    
    # Biomarker-Drug relationships
    for biomarker in biomarkers:
        for drug in drugs:
            relationships.append({
                "source": biomarker,
                "source_type": "biomarker",
                "relationship": "predicts_response_to",
                "target": drug,
                "target_type": "drug"
            })
    
    return relationships[:20]

@api_router.post("/papers/ingest")
async def ingest_papers(req: IngestRequest, user: User = Depends(get_current_user)):
    """Ingest papers from research sources"""
    papers = []
    
    if req.source == "pubmed":
        papers = await fetch_pubmed_papers(req.query, req.max_results)
    elif req.source == "biorxiv":
        papers = await fetch_biorxiv_papers(req.query, req.max_results, "biorxiv")
    elif req.source == "medrxiv":
        papers = await fetch_biorxiv_papers(req.query, req.max_results, "medrxiv")
    elif req.source == "pmc":
        papers = await fetch_pmc_papers(req.query, req.max_results)
    elif req.source == "clinicaltrials":
        papers = await fetch_clinicaltrials(req.query, req.max_results)
    
    ingested = 0
    for paper_data in papers:
        existing = await db.papers.find_one({
            "source": paper_data["source"],
            "external_id": paper_data["external_id"]
        }, {"_id": 0})
        
        if existing:
            continue
        
        # Extract entities
        text = f"{paper_data['title']} {paper_data['abstract']}"
        entities = extract_entities(text)
        relationships = extract_relationships(entities)
        
        paper = {
            "paper_id": f"paper_{uuid.uuid4().hex[:12]}",
            "source": paper_data["source"],
            "external_id": paper_data["external_id"],
            "title": paper_data["title"],
            "authors": paper_data["authors"],
            "abstract": paper_data["abstract"],
            "journal": paper_data.get("journal"),
            "publication_date": paper_data.get("publication_date"),
            "doi": paper_data.get("doi"),
            "url": paper_data.get("url"),
            "keywords": paper_data.get("keywords", []),
            "entities": entities,
            "relationships": relationships,
            "embedded": False,
            "created_at": datetime.now(timezone.utc).isoformat()
        }
        
        await db.papers.insert_one(paper)
        ingested += 1
        
        # Store entities in knowledge graph
        for entity_type, entity_list in entities.items():
            for entity_name in entity_list:
                await db.entities.update_one(
                    {"name": entity_name.lower(), "entity_type": entity_type},
                    {
                        "$setOnInsert": {
                            "entity_id": f"entity_{uuid.uuid4().hex[:12]}",
                            "name": entity_name.lower(),
                            "entity_type": entity_type,
                            "aliases": [],
                            "created_at": datetime.now(timezone.utc).isoformat()
                        },
                        "$addToSet": {"paper_ids": paper["paper_id"]}
                    },
                    upsert=True
                )
        
        # Store relationships
        for rel in relationships:
            await db.relationships.update_one(
                {
                    "source_name": rel["source"].lower(),
                    "relationship_type": rel["relationship"],
                    "target_name": rel["target"].lower()
                },
                {
                    "$setOnInsert": {
                        "relationship_id": f"rel_{uuid.uuid4().hex[:12]}",
                        "source_name": rel["source"].lower(),
                        "source_type": rel["source_type"],
                        "relationship_type": rel["relationship"],
                        "target_name": rel["target"].lower(),
                        "target_type": rel["target_type"],
                        "created_at": datetime.now(timezone.utc).isoformat()
                    },
                    "$addToSet": {"paper_ids": paper["paper_id"]},
                    "$inc": {"evidence_count": 1}
                },
                upsert=True
            )
    
    return {"message": f"Ingested {ingested} papers", "total_found": len(papers), "ingested": ingested}

# ====================== VECTOR SEARCH ======================

def get_paper_collection():
    """Get or create the papers collection in ChromaDB"""
    return chroma_client.get_or_create_collection(
        name="research_papers",
        metadata={"description": "Medical research papers embeddings"}
    )

@api_router.post("/papers/embed")
async def embed_papers(user: User = Depends(get_current_user)):
    """Embed papers into ChromaDB for semantic search"""
    collection = get_paper_collection()
    
    papers = await db.papers.find({"embedded": False}, {"_id": 0}).to_list(100)
    
    if not papers:
        return {"message": "No papers to embed", "embedded": 0}
    
    documents = []
    metadatas = []
    ids = []
    
    for paper in papers:
        text = f"{paper['title']}\n\n{paper['abstract']}"
        documents.append(text)
        metadatas.append({
            "paper_id": paper["paper_id"],
            "source": paper["source"],
            "title": paper["title"],
            "authors": ", ".join(paper.get("authors", [])[:3]),
            "publication_date": paper.get("publication_date", ""),
            "doi": paper.get("doi", "")
        })
        ids.append(paper["paper_id"])
    
    # Add to ChromaDB
    collection.add(
        documents=documents,
        metadatas=metadatas,
        ids=ids
    )
    
    # Mark as embedded
    for paper in papers:
        await db.papers.update_one(
            {"paper_id": paper["paper_id"]},
            {"$set": {"embedded": True}}
        )
    
    return {"message": f"Embedded {len(papers)} papers", "embedded": len(papers)}

@api_router.post("/search/semantic")
async def semantic_search(req: SearchRequest, user: User = Depends(get_current_user)):
    """Semantic search across papers using ChromaDB"""
    collection = get_paper_collection()
    
    try:
        results = collection.query(
            query_texts=[req.query],
            n_results=req.max_results
        )
    except Exception as e:
        logger.error(f"ChromaDB search error: {e}")
        return {"papers": [], "error": str(e)}
    
    papers = []
    if results and results.get("ids"):
        paper_ids = results["ids"][0]
        distances = results.get("distances", [[]])[0]
        
        for i, paper_id in enumerate(paper_ids):
            paper_doc = await db.papers.find_one({"paper_id": paper_id}, {"_id": 0})
            if paper_doc:
                paper_doc["relevance_score"] = 1 - (distances[i] if i < len(distances) else 0)
                if isinstance(paper_doc.get('created_at'), str):
                    paper_doc['created_at'] = datetime.fromisoformat(paper_doc['created_at'])
                papers.append(paper_doc)
    
    return {"papers": papers, "query": req.query, "total": len(papers)}

# ====================== KNOWLEDGE GRAPH ======================

@api_router.post("/graph/query")
async def query_knowledge_graph(req: GraphQueryRequest, user: User = Depends(get_current_user)):
    """Query the knowledge graph for entity relationships"""
    entity = await db.entities.find_one(
        {"name": req.entity_name.lower()},
        {"_id": 0}
    )
    
    if not entity:
        return {"entity": None, "relationships": [], "connected_entities": []}
    
    # Find relationships where this entity is source or target
    relationships = []
    rel_cursor = db.relationships.find(
        {"$or": [
            {"source_name": req.entity_name.lower()},
            {"target_name": req.entity_name.lower()}
        ]},
        {"_id": 0}
    )
    relationships = await rel_cursor.to_list(100)
    
    # Get connected entities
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
    
    return {
        "entity": entity,
        "relationships": relationships,
        "connected_entities": connected_entities
    }

@api_router.get("/graph/stats")
async def get_graph_stats(user: User = Depends(get_current_user)):
    """Get knowledge graph statistics"""
    entity_count = await db.entities.count_documents({})
    relationship_count = await db.relationships.count_documents({})
    paper_count = await db.papers.count_documents({})
    
    # Get entity type distribution
    pipeline = [
        {"$group": {"_id": "$entity_type", "count": {"$sum": 1}}},
        {"$sort": {"count": -1}}
    ]
    entity_types = await db.entities.aggregate(pipeline).to_list(10)
    
    # Get relationship type distribution
    rel_pipeline = [
        {"$group": {"_id": "$relationship_type", "count": {"$sum": 1}}},
        {"$sort": {"count": -1}}
    ]
    relationship_types = await db.relationships.aggregate(rel_pipeline).to_list(10)
    
    return {
        "total_entities": entity_count,
        "total_relationships": relationship_count,
        "total_papers": paper_count,
        "entity_types": {item["_id"]: item["count"] for item in entity_types},
        "relationship_types": {item["_id"]: item["count"] for item in relationship_types}
    }

# ====================== AI CHAT ======================

AVAILABLE_MODELS = {
    "openai": ["gpt-5.2", "gpt-4o", "gpt-4o-mini"],
    "anthropic": ["claude-sonnet-4-5-20250929", "claude-haiku-4-5-20251001"],
    "gemini": ["gemini-3-flash-preview", "gemini-3-pro-preview"]
}

@api_router.get("/chat/models")
async def get_available_models():
    """Get available LLM models"""
    return AVAILABLE_MODELS

@api_router.post("/chat/message")
async def chat_message(req: ChatRequest, user: User = Depends(get_current_user)):
    """Send a message to the AI research copilot"""
    
    # Search for relevant papers
    collection = get_paper_collection()
    try:
        search_results = collection.query(
            query_texts=[req.message],
            n_results=5
        )
    except Exception:
        search_results = {"ids": [[]], "documents": [[]]}
    
    # Get paper details for context
    context_papers = []
    citations = []
    if search_results.get("ids") and search_results["ids"][0]:
        for paper_id in search_results["ids"][0]:
            paper = await db.papers.find_one({"paper_id": paper_id}, {"_id": 0})
            if paper:
                context_papers.append(paper)
                citations.append({
                    "paper_id": paper["paper_id"],
                    "title": paper["title"],
                    "authors": paper.get("authors", [])[:3],
                    "source": paper["source"],
                    "url": paper.get("url", "")
                })
    
    # Build context from papers
    context = ""
    if context_papers:
        context = "Relevant research papers:\n\n"
        for i, paper in enumerate(context_papers, 1):
            context += f"[{i}] {paper['title']}\n"
            context += f"Authors: {', '.join(paper.get('authors', [])[:3])}\n"
            context += f"Abstract: {paper.get('abstract', '')[:500]}...\n\n"
    
    # Query knowledge graph for entities
    entities = extract_entities(req.message)
    graph_context = ""
    for entity_type, entity_list in entities.items():
        for entity_name in entity_list[:2]:
            rels = await db.relationships.find(
                {"$or": [
                    {"source_name": entity_name.lower()},
                    {"target_name": entity_name.lower()}
                ]},
                {"_id": 0}
            ).to_list(5)
            if rels:
                graph_context += f"\nKnowledge graph for {entity_name}:\n"
                for rel in rels:
                    graph_context += f"- {rel['source_name']} {rel['relationship_type']} {rel['target_name']}\n"
    
    # Create LLM chat
    system_message = """You are a Medical Research Copilot, an AI assistant specialized in biomedical research.
You help researchers understand scientific literature, find relevant papers, and synthesize knowledge from multiple sources.

When answering questions:
1. Base your answers on the provided research context when available
2. Cite specific papers using [1], [2], etc. format
3. Be precise and scientific in your language
4. Acknowledge uncertainty when evidence is limited
5. Suggest related topics or papers for further exploration

If no relevant papers are provided, use your general knowledge but note that the answer is not based on the indexed research corpus."""

    if context:
        system_message += f"\n\n{context}"
    if graph_context:
        system_message += f"\n\n{graph_context}"
    
    api_key = os.environ.get("EMERGENT_LLM_KEY")
    if not api_key:
        raise HTTPException(status_code=500, detail="LLM API key not configured")
    
    chat = LlmChat(
        api_key=api_key,
        session_id=f"chat_{req.session_id}",
        system_message=system_message
    )
    
    # Map model names
    provider = req.provider
    model = req.model
    
    if provider == "anthropic":
        if model == "claude-sonnet-4.5":
            model = "claude-sonnet-4-5-20250929"
        elif model == "claude-haiku-4.5":
            model = "claude-haiku-4-5-20251001"
    elif provider == "gemini":
        if model == "gemini-3-flash":
            model = "gemini-3-flash-preview"
        elif model == "gemini-3-pro":
            model = "gemini-3-pro-preview"
    
    chat.with_model(provider, model)
    
    # Get chat history for context
    
    # Send message
    user_message = UserMessage(text=req.message)
    
    try:
        response = await chat.send_message(user_message)
    except Exception as e:
        logger.error(f"LLM error: {e}")
        raise HTTPException(status_code=500, detail=f"AI response failed: {str(e)}")
    
    # Save user message
    user_msg_doc = {
        "message_id": f"msg_{uuid.uuid4().hex[:12]}",
        "session_id": req.session_id,
        "user_id": user.user_id,
        "role": "user",
        "content": req.message,
        "citations": [],
        "model_used": None,
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    await db.chat_messages.insert_one(user_msg_doc)
    
    # Save assistant message
    assistant_msg_doc = {
        "message_id": f"msg_{uuid.uuid4().hex[:12]}",
        "session_id": req.session_id,
        "user_id": user.user_id,
        "role": "assistant",
        "content": response,
        "citations": citations,
        "model_used": f"{provider}/{model}",
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    await db.chat_messages.insert_one(assistant_msg_doc)
    
    return {
        "response": response,
        "citations": citations,
        "model_used": f"{provider}/{model}",
        "message_id": assistant_msg_doc["message_id"]
    }

@api_router.get("/chat/history/{session_id}")
async def get_chat_history(session_id: str, user: User = Depends(get_current_user)):
    """Get chat history for a session"""
    messages = await db.chat_messages.find(
        {"session_id": session_id, "user_id": user.user_id},
        {"_id": 0}
    ).sort("created_at", 1).to_list(100)
    
    return {"messages": messages, "session_id": session_id}

@api_router.get("/chat/sessions")
async def get_chat_sessions(user: User = Depends(get_current_user)):
    """Get all chat sessions for the user"""
    pipeline = [
        {"$match": {"user_id": user.user_id}},
        {"$group": {
            "_id": "$session_id",
            "last_message": {"$last": "$content"},
            "message_count": {"$sum": 1},
            "created_at": {"$first": "$created_at"}
        }},
        {"$sort": {"created_at": -1}},
        {"$limit": 20}
    ]
    
    sessions = await db.chat_messages.aggregate(pipeline).to_list(20)
    return {"sessions": sessions}

@api_router.delete("/chat/session/{session_id}")
async def delete_chat_session(session_id: str, user: User = Depends(get_current_user)):
    """Delete a chat session"""
    result = await db.chat_messages.delete_many({
        "session_id": session_id,
        "user_id": user.user_id
    })
    return {"deleted": result.deleted_count}

# ====================== PAPER LIBRARY ======================

@api_router.get("/papers")
async def get_papers(
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    source: Optional[str] = None,
    user: User = Depends(get_current_user)
):
    """Get paginated papers"""
    query = {}
    if source:
        query["source"] = source
    
    total = await db.papers.count_documents(query)
    skip = (page - 1) * limit
    
    papers = await db.papers.find(query, {"_id": 0}).skip(skip).limit(limit).to_list(limit)
    
    return {
        "papers": papers,
        "total": total,
        "page": page,
        "limit": limit,
        "total_pages": (total + limit - 1) // limit
    }

@api_router.get("/papers/{paper_id}")
async def get_paper(paper_id: str, user: User = Depends(get_current_user)):
    """Get a single paper by ID"""
    paper = await db.papers.find_one({"paper_id": paper_id}, {"_id": 0})
    if not paper:
        raise HTTPException(status_code=404, detail="Paper not found")
    return paper

@api_router.post("/papers/save")
async def save_paper(req: SavePaperRequest, user: User = Depends(get_current_user)):
    """Save a paper to user's library"""
    paper = await db.papers.find_one({"paper_id": req.paper_id}, {"_id": 0})
    if not paper:
        raise HTTPException(status_code=404, detail="Paper not found")
    
    existing = await db.saved_papers.find_one({
        "user_id": user.user_id,
        "paper_id": req.paper_id
    }, {"_id": 0})
    
    if existing:
        await db.saved_papers.update_one(
            {"saved_id": existing["saved_id"]},
            {"$set": {"notes": req.notes, "tags": req.tags}}
        )
        return {"message": "Paper updated", "saved_id": existing["saved_id"]}
    
    saved = {
        "saved_id": f"saved_{uuid.uuid4().hex[:12]}",
        "user_id": user.user_id,
        "paper_id": req.paper_id,
        "notes": req.notes,
        "tags": req.tags,
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    await db.saved_papers.insert_one(saved)
    
    return {"message": "Paper saved", "saved_id": saved["saved_id"]}

@api_router.get("/papers/saved/list")
async def get_saved_papers(user: User = Depends(get_current_user)):
    """Get user's saved papers"""
    saved = await db.saved_papers.find({"user_id": user.user_id}, {"_id": 0}).to_list(100)
    
    papers = []
    for s in saved:
        paper = await db.papers.find_one({"paper_id": s["paper_id"]}, {"_id": 0})
        if paper:
            paper["saved_info"] = s
            papers.append(paper)
    
    return {"papers": papers, "total": len(papers)}

@api_router.delete("/papers/saved/{saved_id}")
async def remove_saved_paper(saved_id: str, user: User = Depends(get_current_user)):
    """Remove a paper from user's library"""
    result = await db.saved_papers.delete_one({
        "saved_id": saved_id,
        "user_id": user.user_id
    })
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Saved paper not found")
    return {"message": "Paper removed"}

# ====================== RESEARCH TRENDS ======================

@api_router.get("/trends/overview")
async def get_trends_overview(user: User = Depends(get_current_user)):
    """Get research trends overview - hot topics, emerging entities, trending areas"""
    
    # Get top entities by paper count
    top_entities_pipeline = [
        {"$match": {"paper_ids": {"$exists": True, "$ne": []}}},
        {"$project": {
            "_id": 0,
            "name": 1,
            "entity_type": 1,
            "paper_count": {"$size": "$paper_ids"}
        }},
        {"$sort": {"paper_count": -1}},
        {"$limit": 20}
    ]
    top_entities = await db.entities.aggregate(top_entities_pipeline).to_list(20)
    
    # Get top entities by type
    entities_by_type = {}
    for entity_type in ["drugs", "diseases", "genes", "biomarkers"]:
        type_pipeline = [
            {"$match": {"entity_type": entity_type, "paper_ids": {"$exists": True, "$ne": []}}},
            {"$project": {
                "_id": 0,
                "name": 1,
                "entity_type": 1,
                "paper_count": {"$size": "$paper_ids"}
            }},
            {"$sort": {"paper_count": -1}},
            {"$limit": 10}
        ]
        entities_by_type[entity_type] = await db.entities.aggregate(type_pipeline).to_list(10)
    
    # Get hot relationships (most evidence)
    hot_relationships_pipeline = [
        {"$sort": {"evidence_count": -1}},
        {"$limit": 15},
        {"$project": {"_id": 0}}
    ]
    hot_relationships = await db.relationships.aggregate(hot_relationships_pipeline).to_list(15)
    
    # Get papers by source distribution
    source_pipeline = [
        {"$group": {"_id": "$source", "count": {"$sum": 1}}},
        {"$sort": {"count": -1}}
    ]
    papers_by_source = await db.papers.aggregate(source_pipeline).to_list(10)
    
    # Get recent papers (last 30 days of ingestion)
    thirty_days_ago = (datetime.now(timezone.utc) - timedelta(days=30)).isoformat()
    recent_papers = await db.papers.find(
        {"created_at": {"$gte": thirty_days_ago}},
        {"_id": 0, "paper_id": 1, "title": 1, "source": 1, "publication_date": 1, "entities": 1}
    ).sort("created_at", -1).to_list(20)
    
    # Calculate trending topics (entities appearing in recent papers)
    recent_entity_counts = {}
    for paper in recent_papers:
        for entity_type, entities in paper.get("entities", {}).items():
            for entity in entities:
                key = f"{entity_type}:{entity}"
                recent_entity_counts[key] = recent_entity_counts.get(key, 0) + 1
    
    trending_topics = sorted(
        [{"name": k.split(":")[1], "type": k.split(":")[0], "count": v} 
         for k, v in recent_entity_counts.items()],
        key=lambda x: x["count"],
        reverse=True
    )[:15]
    
    # Get publication year distribution
    year_pipeline = [
        {"$match": {"publication_date": {"$exists": True, "$ne": None, "$ne": ""}}},
        {"$group": {"_id": "$publication_date", "count": {"$sum": 1}}},
        {"$sort": {"_id": -1}},
        {"$limit": 10}
    ]
    papers_by_year = await db.papers.aggregate(year_pipeline).to_list(10)
    
    return {
        "top_entities": top_entities,
        "entities_by_type": entities_by_type,
        "hot_relationships": hot_relationships,
        "papers_by_source": {item["_id"]: item["count"] for item in papers_by_source},
        "recent_papers": recent_papers,
        "trending_topics": trending_topics,
        "papers_by_year": [{**p, "_id": None} for p in papers_by_year]  # Clean _id
    }

@api_router.get("/trends/entity/{entity_type}")
async def get_entity_trends(entity_type: str, user: User = Depends(get_current_user)):
    """Get detailed trends for a specific entity type"""
    
    # Validate entity type
    valid_types = ["drugs", "diseases", "genes", "biomarkers", "outcomes"]
    if entity_type not in valid_types:
        raise HTTPException(status_code=400, detail=f"Invalid entity type. Must be one of: {valid_types}")
    
    # Get all entities of this type with paper counts
    pipeline = [
        {"$match": {"entity_type": entity_type, "paper_ids": {"$exists": True, "$ne": []}}},
        {"$project": {
            "_id": 0,
            "name": 1,
            "entity_type": 1,
            "paper_count": {"$size": "$paper_ids"},
            "paper_ids": 1
        }},
        {"$sort": {"paper_count": -1}},
        {"$limit": 50}
    ]
    entities = await db.entities.aggregate(pipeline).to_list(50)
    
    # Get relationships for top entities
    top_entity_names = [e["name"] for e in entities[:10]]
    relationships = await db.relationships.find(
        {"$or": [
            {"source_name": {"$in": top_entity_names}},
            {"target_name": {"$in": top_entity_names}}
        ]},
        {"_id": 0}
    ).to_list(100)
    
    # Calculate co-occurrence matrix for top entities
    co_occurrence = {}
    for rel in relationships:
        src = rel["source_name"]
        tgt = rel["target_name"]
        key = f"{src}|{tgt}" if src < tgt else f"{tgt}|{src}"
        co_occurrence[key] = co_occurrence.get(key, 0) + rel.get("evidence_count", 1)
    
    top_co_occurrences = sorted(
        [{"pair": k.split("|"), "count": v} for k, v in co_occurrence.items()],
        key=lambda x: x["count"],
        reverse=True
    )[:20]
    
    return {
        "entity_type": entity_type,
        "entities": entities,
        "relationships": relationships,
        "co_occurrences": top_co_occurrences,
        "total_count": len(entities)
    }

@api_router.get("/trends/emerging")
async def get_emerging_research(user: User = Depends(get_current_user)):
    """Get emerging research areas based on recent paper ingestion"""
    
    # Get papers from the last 7 days of ingestion
    seven_days_ago = (datetime.now(timezone.utc) - timedelta(days=7)).isoformat()
    recent_papers = await db.papers.find(
        {"created_at": {"$gte": seven_days_ago}},
        {"_id": 0}
    ).to_list(100)
    
    if not recent_papers:
        # Fall back to all papers if no recent ones
        recent_papers = await db.papers.find({}, {"_id": 0}).limit(50).to_list(50)
    
    # Analyze entity frequency in recent papers
    entity_freq = {"drugs": {}, "diseases": {}, "genes": {}, "biomarkers": {}}
    relationship_freq = {}
    
    for paper in recent_papers:
        for entity_type, entities in paper.get("entities", {}).items():
            if entity_type in entity_freq:
                for entity in entities:
                    entity_freq[entity_type][entity] = entity_freq[entity_type].get(entity, 0) + 1
        
        for rel in paper.get("relationships", []):
            rel_key = f"{rel.get('source', '')}|{rel.get('relationship', '')}|{rel.get('target', '')}"
            relationship_freq[rel_key] = relationship_freq.get(rel_key, 0) + 1
    
    # Sort and format emerging entities
    emerging = {}
    for entity_type, freq in entity_freq.items():
        sorted_entities = sorted(freq.items(), key=lambda x: x[1], reverse=True)[:10]
        emerging[entity_type] = [{"name": name, "count": count} for name, count in sorted_entities]
    
    # Get emerging relationships
    sorted_rels = sorted(relationship_freq.items(), key=lambda x: x[1], reverse=True)[:10]
    emerging_relationships = []
    for rel_key, count in sorted_rels:
        parts = rel_key.split("|")
        if len(parts) == 3:
            emerging_relationships.append({
                "source": parts[0],
                "relationship": parts[1],
                "target": parts[2],
                "count": count
            })
    
    # Identify hot research areas (combinations of diseases + drugs)
    hot_areas = []
    for disease, d_count in list(entity_freq.get("diseases", {}).items())[:5]:
        for drug, dr_count in list(entity_freq.get("drugs", {}).items())[:5]:
            score = d_count + dr_count
            hot_areas.append({
                "disease": disease,
                "drug": drug,
                "combined_score": score
            })
    
    hot_areas = sorted(hot_areas, key=lambda x: x["combined_score"], reverse=True)[:10]
    
    return {
        "emerging_entities": emerging,
        "emerging_relationships": emerging_relationships,
        "hot_research_areas": hot_areas,
        "papers_analyzed": len(recent_papers),
        "time_period": "last 7 days"
    }

@api_router.get("/trends/timeline")
async def get_research_timeline(
    entity_name: Optional[str] = None,
    user: User = Depends(get_current_user)
):
    """Get research activity timeline"""
    
    # If entity specified, filter papers containing that entity
    if entity_name:
        entity = await db.entities.find_one({"name": entity_name.lower()}, {"_id": 0})
        if entity and entity.get("paper_ids"):
            papers = await db.papers.find(
                {"paper_id": {"$in": entity["paper_ids"]}},
                {"_id": 0, "paper_id": 1, "title": 1, "publication_date": 1, "source": 1, "created_at": 1}
            ).to_list(100)
        else:
            papers = []
    else:
        papers = await db.papers.find(
            {},
            {"_id": 0, "paper_id": 1, "title": 1, "publication_date": 1, "source": 1, "created_at": 1}
        ).to_list(500)
    
    # Group by publication year
    by_year = {}
    for paper in papers:
        year = paper.get("publication_date", "Unknown")
        if year and len(str(year)) >= 4:
            year = str(year)[:4]
        else:
            year = "Unknown"
        
        if year not in by_year:
            by_year[year] = {"count": 0, "sources": {}}
        by_year[year]["count"] += 1
        source = paper.get("source", "unknown")
        by_year[year]["sources"][source] = by_year[year]["sources"].get(source, 0) + 1
    
    # Sort by year
    timeline = [
        {"year": year, "count": data["count"], "sources": data["sources"]}
        for year, data in sorted(by_year.items(), key=lambda x: x[0], reverse=True)
        if year != "Unknown"
    ]
    
    return {
        "timeline": timeline,
        "total_papers": len(papers),
        "entity_filter": entity_name
    }

# ====================== STREAMING CHAT ======================

@api_router.post("/chat/stream")
async def chat_stream(req: ChatRequest, request: Request):
    """Stream AI responses for real-time chat experience"""
    
    # Authenticate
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
    
    # Search for relevant papers
    collection = get_paper_collection()
    try:
        search_results = collection.query(
            query_texts=[req.message],
            n_results=5
        )
    except Exception:
        search_results = {"ids": [[]], "documents": [[]]}
    
    # Get paper details for context
    context_papers = []
    citations = []
    if search_results.get("ids") and search_results["ids"][0]:
        for paper_id in search_results["ids"][0]:
            paper = await db.papers.find_one({"paper_id": paper_id}, {"_id": 0})
            if paper:
                context_papers.append(paper)
                citations.append({
                    "paper_id": paper["paper_id"],
                    "title": paper["title"],
                    "authors": paper.get("authors", [])[:3],
                    "source": paper["source"],
                    "url": paper.get("url", "")
                })
    
    # Build context
    context = ""
    if context_papers:
        context = "Relevant research papers:\n\n"
        for i, paper in enumerate(context_papers, 1):
            context += f"[{i}] {paper['title']}\n"
            context += f"Authors: {', '.join(paper.get('authors', [])[:3])}\n"
            context += f"Abstract: {paper.get('abstract', '')[:500]}...\n\n"
    
    system_message = """You are a Medical Research Copilot, an AI assistant specialized in biomedical research.
You help researchers understand scientific literature, find relevant papers, and synthesize knowledge from multiple sources.

When answering questions:
1. Base your answers on the provided research context when available
2. Cite specific papers using [1], [2], etc. format
3. Be precise and scientific in your language
4. Acknowledge uncertainty when evidence is limited
5. Suggest related topics or papers for further exploration

If no relevant papers are provided, use your general knowledge but note that the answer is not based on the indexed research corpus."""

    if context:
        system_message += f"\n\n{context}"
    
    api_key = os.environ.get("EMERGENT_LLM_KEY")
    if not api_key:
        raise HTTPException(status_code=500, detail="LLM API key not configured")
    
    async def generate():
        # Send citations first
        yield f"data: {json.dumps({'type': 'citations', 'data': citations})}\n\n"
        
        try:
            chat = LlmChat(
                api_key=api_key,
                session_id=f"stream_{req.session_id}",
                system_message=system_message
            )
            
            # Map model names
            provider = req.provider
            model = req.model
            
            if provider == "anthropic":
                if model == "claude-sonnet-4.5":
                    model = "claude-sonnet-4-5-20250929"
                elif model == "claude-haiku-4.5":
                    model = "claude-haiku-4-5-20251001"
            elif provider == "gemini":
                if model == "gemini-3-flash":
                    model = "gemini-3-flash-preview"
                elif model == "gemini-3-pro":
                    model = "gemini-3-pro-preview"
            
            chat.with_model(provider, model)
            
            user_message = UserMessage(text=req.message)
            response = await chat.send_message(user_message)
            
            # Stream the response in chunks
            chunk_size = 50
            for i in range(0, len(response), chunk_size):
                chunk = response[i:i + chunk_size]
                yield f"data: {json.dumps({'type': 'content', 'data': chunk})}\n\n"
                await asyncio.sleep(0.02)
            
            # Save messages to database
            user_msg_doc = {
                "message_id": f"msg_{uuid.uuid4().hex[:12]}",
                "session_id": req.session_id,
                "user_id": user_doc["user_id"],
                "role": "user",
                "content": req.message,
                "citations": [],
                "model_used": None,
                "created_at": datetime.now(timezone.utc).isoformat()
            }
            await db.chat_messages.insert_one(user_msg_doc)
            
            assistant_msg_doc = {
                "message_id": f"msg_{uuid.uuid4().hex[:12]}",
                "session_id": req.session_id,
                "user_id": user_doc["user_id"],
                "role": "assistant",
                "content": response,
                "citations": citations,
                "model_used": f"{provider}/{model}",
                "created_at": datetime.now(timezone.utc).isoformat()
            }
            await db.chat_messages.insert_one(assistant_msg_doc)
            
            yield f"data: {json.dumps({'type': 'done', 'model_used': f'{provider}/{model}'})}\n\n"
            
        except Exception as e:
            logger.error(f"Stream error: {e}")
            yield f"data: {json.dumps({'type': 'error', 'data': str(e)})}\n\n"
    
    return StreamingResponse(
        generate(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no"
        }
    )

# ====================== PDF PARSING (GROBID-STYLE) ======================

async def parse_pdf_from_url(pdf_url: str) -> Dict:
    """Parse PDF from URL using basic extraction (GROBID-compatible format)"""
    # For now, extract metadata from common PDF sources
    # Full GROBID would require running GROBID server
    
    parsed = {
        "title": "",
        "authors": [],
        "abstract": "",
        "sections": [],
        "references": []
    }
    
    # Try to extract from common sources
    if "arxiv.org" in pdf_url or "biorxiv.org" in pdf_url:
        # Extract DOI/ID from URL
        doi_match = re.search(r'10\.\d+/[\w\.\-/]+', pdf_url)
        if doi_match:
            parsed["doi"] = doi_match.group()
    
    return parsed

@api_router.post("/pdf/parse")
async def parse_pdf(req: PDFUploadRequest, user: User = Depends(get_current_user)):
    """Parse a PDF from URL and extract structured content"""
    try:
        parsed = await parse_pdf_from_url(req.url)
        
        # If title provided, use it
        if req.title:
            parsed["title"] = req.title
        
        # Extract entities from any text we found
        text = f"{parsed.get('title', '')} {parsed.get('abstract', '')}"
        if text.strip():
            parsed["entities"] = extract_entities(text)
        
        return {
            "status": "parsed",
            "url": req.url,
            "content": parsed
        }
    except Exception as e:
        logger.error(f"PDF parse error: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to parse PDF: {str(e)}")

# ====================== RESEARCH ALERTS ======================

@api_router.post("/alerts/create")
async def create_alert(req: CreateAlertRequest, user: User = Depends(get_current_user)):
    """Create a new research alert for automatic paper monitoring"""
    alert = {
        "alert_id": f"alert_{uuid.uuid4().hex[:12]}",
        "user_id": user.user_id,
        "name": req.name,
        "query": req.query,
        "sources": req.sources,
        "frequency": req.frequency,
        "entity_filters": req.entity_filters,
        "enabled": True,
        "last_run": None,
        "matches_count": 0,
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    
    await db.research_alerts.insert_one(alert)
    alert.pop("_id", None)
    
    return {"message": "Alert created", "alert": alert}

@api_router.get("/alerts")
async def get_alerts(user: User = Depends(get_current_user)):
    """Get all research alerts for the current user"""
    alerts = await db.research_alerts.find(
        {"user_id": user.user_id},
        {"_id": 0}
    ).to_list(50)
    
    return {"alerts": alerts}

@api_router.get("/alerts/{alert_id}")
async def get_alert(alert_id: str, user: User = Depends(get_current_user)):
    """Get a specific alert with its matches"""
    alert = await db.research_alerts.find_one(
        {"alert_id": alert_id, "user_id": user.user_id},
        {"_id": 0}
    )
    
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")
    
    # Get recent matches
    matches = await db.alert_matches.find(
        {"alert_id": alert_id},
        {"_id": 0}
    ).sort("matched_at", -1).to_list(20)
    
    # Get paper details for matches
    paper_ids = [m["paper_id"] for m in matches]
    papers = []
    for pid in paper_ids:
        paper = await db.papers.find_one({"paper_id": pid}, {"_id": 0})
        if paper:
            papers.append(paper)
    
    return {"alert": alert, "matches": matches, "papers": papers}

@api_router.put("/alerts/{alert_id}")
async def update_alert(alert_id: str, req: CreateAlertRequest, user: User = Depends(get_current_user)):
    """Update an existing alert"""
    result = await db.research_alerts.update_one(
        {"alert_id": alert_id, "user_id": user.user_id},
        {"$set": {
            "name": req.name,
            "query": req.query,
            "sources": req.sources,
            "frequency": req.frequency,
            "entity_filters": req.entity_filters
        }}
    )
    
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Alert not found")
    
    return {"message": "Alert updated"}

@api_router.delete("/alerts/{alert_id}")
async def delete_alert(alert_id: str, user: User = Depends(get_current_user)):
    """Delete an alert"""
    result = await db.research_alerts.delete_one(
        {"alert_id": alert_id, "user_id": user.user_id}
    )
    
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Alert not found")
    
    # Also delete matches
    await db.alert_matches.delete_many({"alert_id": alert_id})
    
    return {"message": "Alert deleted"}

@api_router.post("/alerts/{alert_id}/toggle")
async def toggle_alert(alert_id: str, user: User = Depends(get_current_user)):
    """Enable/disable an alert"""
    alert = await db.research_alerts.find_one(
        {"alert_id": alert_id, "user_id": user.user_id},
        {"_id": 0}
    )
    
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")
    
    new_status = not alert.get("enabled", True)
    await db.research_alerts.update_one(
        {"alert_id": alert_id},
        {"$set": {"enabled": new_status}}
    )
    
    return {"message": f"Alert {'enabled' if new_status else 'disabled'}", "enabled": new_status}

@api_router.post("/alerts/{alert_id}/run")
async def run_alert(alert_id: str, user: User = Depends(get_current_user)):
    """Manually run an alert to find new matches"""
    alert = await db.research_alerts.find_one(
        {"alert_id": alert_id, "user_id": user.user_id},
        {"_id": 0}
    )
    
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")
    
    # Search for matching papers
    query = alert["query"]
    new_matches = 0
    
    for source in alert["sources"]:
        try:
            if source == "pubmed":
                papers = await fetch_pubmed_papers(query, 20)
            elif source == "pmc":
                papers = await fetch_pmc_papers(query, 20)
            elif source == "biorxiv":
                papers = await fetch_biorxiv_papers(query, 20, "biorxiv")
            elif source == "medrxiv":
                papers = await fetch_biorxiv_papers(query, 20, "medrxiv")
            else:
                continue
            
            for paper_data in papers:
                # Check if paper already exists
                paper_id = await process_and_store_paper(paper_data)
                if paper_id:
                    # Check entity filters if any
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
                    
                    # Create match
                    existing_match = await db.alert_matches.find_one({
                        "alert_id": alert_id,
                        "paper_id": paper_id
                    })
                    
                    if not existing_match:
                        await db.alert_matches.insert_one({
                            "match_id": f"match_{uuid.uuid4().hex[:12]}",
                            "alert_id": alert_id,
                            "paper_id": paper_id,
                            "matched_at": datetime.now(timezone.utc).isoformat(),
                            "seen": False
                        })
                        new_matches += 1
        except Exception as e:
            logger.error(f"Alert run error for {source}: {e}")
    
    # Update alert
    await db.research_alerts.update_one(
        {"alert_id": alert_id},
        {
            "$set": {"last_run": datetime.now(timezone.utc).isoformat()},
            "$inc": {"matches_count": new_matches}
        }
    )
    
    # Embed new papers
    await embed_papers_batch()
    
    return {"message": "Alert run complete", "new_matches": new_matches}

@api_router.get("/alerts/matches/unread")
async def get_unread_matches(user: User = Depends(get_current_user)):
    """Get count of unread alert matches"""
    # Get user's alerts
    alerts = await db.research_alerts.find(
        {"user_id": user.user_id},
        {"alert_id": 1}
    ).to_list(100)
    
    alert_ids = [a["alert_id"] for a in alerts]
    
    unread_count = await db.alert_matches.count_documents({
        "alert_id": {"$in": alert_ids},
        "seen": False
    })
    
    return {"unread_count": unread_count}

@api_router.post("/alerts/matches/mark-read")
async def mark_matches_read(user: User = Depends(get_current_user)):
    """Mark all matches as read"""
    alerts = await db.research_alerts.find(
        {"user_id": user.user_id},
        {"alert_id": 1}
    ).to_list(100)
    
    alert_ids = [a["alert_id"] for a in alerts]
    
    result = await db.alert_matches.update_many(
        {"alert_id": {"$in": alert_ids}, "seen": False},
        {"$set": {"seen": True}}
    )
    
    return {"message": f"Marked {result.modified_count} matches as read"}

# ====================== SPECIALIZED TOPICS INGESTION ======================

@api_router.post("/pipeline/ingest-specialized")
async def ingest_specialized_topics(background_tasks: BackgroundTasks, user: User = Depends(get_current_user)):
    """Launch background ingestion from specialized medical topics"""
    global ingestion_status
    
    if ingestion_status["running"]:
        return {"message": "Ingestion already running", "status": ingestion_status}
    
    # Use specialized topics as queries (PubMed only for focused results)
    topics = SPECIALIZED_TOPICS[:15]
    
    async def _run_specialized():
        global ingestion_status
        ingestion_status.update({
            "running": True,
            "progress": 0,
            "total_queries": len(topics),
            "current_query": "",
            "results": {"pubmed": {"found": 0, "ingested": 0}},
            "started_at": datetime.now(timezone.utc).isoformat(),
            "completed_at": None,
            "error": None
        })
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
                    del papers
                except Exception as e:
                    logger.error(f"Topic ingestion error for '{topic}': {e}")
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
            gc.collect()
    
    background_tasks.add_task(_run_specialized)
    
    return {
        "message": f"Background specialized ingestion started ({len(topics)} topics)",
        "topics": topics,
        "status": "running"
    }

@api_router.get("/topics/available")
async def get_available_topics():
    """Get list of specialized medical topics available for ingestion"""
    return {
        "topics": SPECIALIZED_TOPICS,
        "categories": {
            "oncology": SPECIALIZED_TOPICS[0:4],
            "neurology": SPECIALIZED_TOPICS[4:8],
            "cardiology": SPECIALIZED_TOPICS[8:11],
            "infectious": SPECIALIZED_TOPICS[11:14],
            "genetics": SPECIALIZED_TOPICS[14:17],
            "metabolic": SPECIALIZED_TOPICS[17:20],
            "immunology": SPECIALIZED_TOPICS[20:22],
            "respiratory": SPECIALIZED_TOPICS[22:24],
            "psychiatry": SPECIALIZED_TOPICS[24:26]
        }
    }

# ====================== ROOT ======================

@api_router.get("/")
async def root():
    return {"message": "Medical Research Copilot API", "version": "1.0.0"}

@api_router.get("/health")
async def health():
    return {"status": "healthy", "timestamp": datetime.now(timezone.utc).isoformat()}

# Include router and setup middleware
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()
