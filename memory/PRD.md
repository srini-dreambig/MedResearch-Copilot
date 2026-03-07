# Medical Research Copilot Platform - PRD

## Original Problem Statement
Build a Medical Research Copilot Platform that converts millions of research papers into structured medical intelligence and allows AI to reason over them. Primary data sources include PubMed, PubMed Central, bioRxiv, and medRxiv.

## User Choices
1. **LLM Integration**: Emergent LLM key with multi-model support (GPT-5.2, Claude, Gemini) - user selectable
2. **Scope**: Full MVP (ingestion pipeline + semantic search + knowledge graph + multi-agent + chat UI)
3. **Data Sources**: Real PubMed/bioRxiv/medRxiv APIs for live paper ingestion - no mock data
4. **Authentication**: Emergent-managed Google social login
5. **Theme**: Multi-mode support (dark/light) based on user preference
6. **UI Style**: Compact with small typography, professional linear icons, no emojis

## Architecture

### Tech Stack
- **Backend**: FastAPI + Python
- **Database**: MongoDB (papers, entities, relationships, users, sessions, messages)
- **Vector DB**: ChromaDB (semantic search)
- **AI**: Emergent LLM key (OpenAI, Anthropic, Gemini models)
- **Frontend**: React + Tailwind CSS
- **Auth**: Emergent Google OAuth

### System Layers
1. **Research Data Ingestion** - PubMed E-utilities API, bioRxiv/medRxiv API
2. **Document Processing** - Entity extraction (drugs, diseases, genes, biomarkers)
3. **Knowledge Storage** - ChromaDB (vector), MongoDB (knowledge graph)
4. **AI Reasoning Layer** - Multi-model LLM chat with context
5. **Copilot Interface** - React dashboard

## User Personas
1. **Medical Researcher** - Needs to search literature, understand drug-disease relationships
2. **Clinician** - Wants evidence-based answers about treatments and biomarkers
3. **Data Scientist** - Explores knowledge graph, analyzes entity relationships

## Core Requirements (Static)
- [x] Paper ingestion from PubMed, bioRxiv, medRxiv
- [x] Semantic search with ChromaDB embeddings
- [x] Knowledge graph with entities and relationships
- [x] AI chat with multi-model support
- [x] Evidence panel with citations
- [x] Dark/light theme toggle
- [x] User authentication (Emergent Google OAuth)
- [x] Paper library with save functionality

## What's Been Implemented
**Date: 2026-03-07**

### Backend (server.py)
- FastAPI app with all API endpoints
- MongoDB collections: users, user_sessions, papers, entities, relationships, chat_messages, saved_papers
- PubMed E-utilities integration (esearch, efetch)
- bioRxiv/medRxiv API integration
- ChromaDB for semantic search
- Entity extraction (drugs, diseases, genes, biomarkers)
- Relationship extraction (treats, associated_with, predicts)
- AI chat with Emergent LLM key (multi-model)
- Auth endpoints (session, me, logout, preferences)

### Frontend (React)
- Landing page with features overview
- Dashboard with tabbed interface:
  - Research Chat (AI conversation with citations)
  - Semantic Search (natural language paper search)
  - Paper Library (view/save papers)
  - Knowledge Graph (entity exploration)
  - Ingest Papers (import from sources)
- Model selector (OpenAI/Anthropic/Gemini)
- Theme toggle (dark/light)
- Auth flow with Emergent Google OAuth

### Testing Results (iteration_1.json)
- Backend: 100%
- Frontend: 95%
- Integration: 95%

## Prioritized Backlog

### P0 - Critical (Not Done)
- None remaining for MVP

### P1 - High Priority
- [ ] Full-text PDF parsing with GROBID integration
- [ ] Real-time paper streaming during ingestion
- [ ] Batch embedding for large paper sets
- [ ] Export citations to reference managers

### P2 - Medium Priority
- [ ] Interactive knowledge graph visualization (D3.js/vis.js)
- [ ] Paper annotation and highlighting
- [ ] Collaboration features (shared collections)
- [ ] Trend analysis over time
- [ ] Drug discovery insights

### P3 - Nice to Have
- [ ] Email notifications for new papers
- [ ] API rate limiting dashboard
- [ ] Admin panel for corpus management
- [ ] Mobile responsive improvements

## Next Tasks
1. Add real-time streaming for AI responses
2. Implement full-text PDF processing
3. Create interactive graph visualization
4. Add paper annotation features
5. Implement batch operations for large-scale ingestion
