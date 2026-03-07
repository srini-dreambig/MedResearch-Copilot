from pydantic import BaseModel, Field, ConfigDict
from typing import List, Optional, Dict, Any
from datetime import datetime, timezone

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

class Paper(BaseModel):
    model_config = ConfigDict(extra="ignore")
    paper_id: str
    source: str
    external_id: str
    title: str
    authors: List[str] = []
    abstract: str = ""
    full_text: str = ""
    journal: Optional[str] = None
    publication_date: Optional[str] = None
    doi: Optional[str] = None
    url: Optional[str] = None
    keywords: List[str] = []
    entities: Dict[str, List[str]] = Field(default_factory=dict)
    relationships: List[Dict[str, str]] = []
    evidence_score: Optional[float] = None
    embedded: bool = False
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class ResearchAlert(BaseModel):
    model_config = ConfigDict(extra="ignore")
    alert_id: str
    user_id: str
    name: str
    query: str
    sources: List[str] = ["pubmed", "pmc", "biorxiv", "medrxiv"]
    frequency: str = "daily"
    entity_filters: Dict[str, List[str]] = Field(default_factory=dict)
    enabled: bool = True
    last_run: Optional[datetime] = None
    matches_count: int = 0
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

# ====================== REQUEST/RESPONSE MODELS ======================

class SessionRequest(BaseModel):
    session_id: str

class ChatRequest(BaseModel):
    message: str
    session_id: str
    model: str = "gpt-5.2"
    provider: str = "openai"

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

class CreateAlertRequest(BaseModel):
    name: str
    query: str
    sources: List[str] = ["pubmed", "pmc", "biorxiv", "medrxiv"]
    frequency: str = "daily"
    entity_filters: Dict[str, List[str]] = Field(default_factory=dict)

class PDFUploadRequest(BaseModel):
    url: str
    title: Optional[str] = None

class WorkspaceCreateRequest(BaseModel):
    name: str
    description: str = ""

class WorkspaceAnnotationRequest(BaseModel):
    paper_id: str
    content: str
    highlight_text: str = ""
    tags: List[str] = []

class CollaborationInviteRequest(BaseModel):
    workspace_id: str
    email: str
    role: str = "viewer"

class CommentRequest(BaseModel):
    workspace_id: str
    paper_id: Optional[str] = None
    content: str
    parent_id: Optional[str] = None
