# Medical Research Copilot Platform - PRD

## Architecture
```
Frontend (React + Tailwind + Recharts + D3.js)
   -> react-router nested routes: /dashboard/{chat,search,library,workspace,graph,trends,alerts,ingest}
   
Backend (FastAPI + Motor + ChromaDB)
   -> Modular: routes/{auth,chat,papers,alerts,graph,workspace}.py
   -> Services: services/{reasoning,nlp,ingestion,pdf_parser}.py
   -> Models: models/schemas.py
   -> Database: db.py (MongoDB + ChromaDB)

Data Sources: PubMed, PMC, bioRxiv, medRxiv, ClinicalTrials.gov
AI: Multi-agent reasoning (Literature Review, Evidence Synthesis, Drug Discovery, Clinical Insights)
Auth: Emergent Google OAuth
```

## Implemented Features (as of 2026-03-07)

### Phase 1 - Refactoring (DONE)
- [x] Backend server.py (2200 lines) split into 6 route modules + 4 services + models + db
- [x] Frontend Dashboard.js (1500 lines) split into 8 page components with react-router-dom
- [x] Clean separation of concerns

### Phase 2 - Core Features (DONE)
- [x] **Multi-agent AI reasoning** - 4 specialized agents (Literature Review, Evidence Synthesis, Drug Discovery, Clinical Insights) with orchestrator synthesis
- [x] **Evidence scoring** - Papers scored 0-1 based on metadata quality (abstract length, author count, DOI, journal type, entity richness)
- [x] **Contradiction detection** - Identifies potential treatment-vs-association contradictions across knowledge graph
- [x] **PDF parsing** - Full-text extraction via Europe PMC API (DOI-based lookup, PMC full text XML parsing)
- [x] **All 5 data sources working** - PubMed, PMC, bioRxiv (via Europe PMC), medRxiv (via Europe PMC), ClinicalTrials.gov
- [x] **Background pipeline** - FastAPI BackgroundTasks with progress tracking, memory-safe batching

### Phase 3 - User Features (DONE)  
- [x] **Paper Workspace** - Create workspaces, add/remove papers, search to add
- [x] **Paper Annotations** - Add notes with tags to papers within workspaces
- [x] **Collaboration** - Invite collaborators by email with role-based access (viewer/editor/admin)
- [x] **Comments** - Threaded discussion within workspaces
- [x] **Research Alerts** - Create, toggle, run, delete alerts with match tracking
- [x] **Streaming AI Chat** - SSE streaming with multi-agent responses
- [x] **Advanced Trends** - Emerging research areas, entity analysis, timeline, hot areas

## API Endpoints (42 total)
- Auth: /api/auth/{session,me,logout,preferences}
- Chat: /api/chat/{models,message,stream,history,sessions,session}
- Papers: /api/papers/{ingest,embed,list,get,save,saved/list,saved/delete}
- Pipeline: /api/pipeline/{ingest-all,status,ingest-specialized}
- Graph: /api/graph/{query,stats,evidence-analysis}
- Trends: /api/trends/{overview,entity,emerging,timeline}
- Search: /api/search/semantic
- Alerts: /api/alerts/{create,list,get,update,delete,toggle,run,matches}
- Workspace: /api/workspace/{create,list,get,add-paper,remove-paper,delete,annotate,invite,comment}
- PDF: /api/pdf/parse
- Topics: /api/topics/available

## Database Collections
- papers, entities, relationships (knowledge graph)
- users, user_sessions (auth)
- chat_messages (AI conversations)
- research_alerts, alert_matches (monitoring)
- workspaces, annotations, comments (collaboration)
- saved_papers (user library)

## Testing Status
- Backend: 100% (13/13 ingestion tests passed, all 5 sources verified)
- Frontend: 100% (all 8 pages load, navigation works)
- Test reports: /app/test_reports/iteration_7.json

## Known Limitations
- bioRxiv/medRxiv use Europe PMC as proxy (direct API unreachable from container)
- ClinicalTrials.gov uses curl subprocess (httpx blocked by TLS fingerprinting)
- Chat timeouts possible with slow LLM responses (502 on proxy timeout)
- PDF full-text only available for PMC-indexed papers

## Data State (as of 2026-03-09)
- Total papers: 734+ across all 5 sources
- All papers embedded in ChromaDB (734+ vectors)
- Sources: PubMed (~345), PMC (~69), bioRxiv (~155), medRxiv (~155), ClinicalTrials (~10)

## Next Steps
- P0: Backend migration to InsForge (user-requested)
- P1: Integrate GROBID for full-text PDF parsing
- P1: Implement multi-agent AI reasoning system (LangGraph/CrewAI)
- P2: Evidence Scoring & contradictory paper detection
- P2: Paper Workspace enhancements
