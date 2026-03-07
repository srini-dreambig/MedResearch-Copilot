# Medical Research Copilot Platform - PRD

## 5-Layer Architecture Implementation

```
+---------------------------+
|   Research Sources        |  Layer 1: PubMed, PMC, bioRxiv, medRxiv, ClinicalTrials.gov
+-----------+---------------+
            |
+-----------v---------------+
|  Ingestion Pipeline       |  Layer 2: Background batch processing, metadata extraction
+-----------+---------------+
            |
+-----------v---------------+
| Document Processing       |  Layer 3: NLP entity extraction (drugs, diseases, genes, biomarkers)
+-----------+---------------+
            |
+----------+-+--------------+
| Vector DB| Knowledge Graph|  Layer 4: ChromaDB + MongoDB graph storage
+----+-----+------+---------+
     +------+-----+
            |
+-----------v---------------+
| AI Reasoning Layer        |  Layer 5: Multi-model LLM (GPT-5.2, Claude, Gemini) + Agents
+-----------+---------------+
            |
+-----------v---------------+
| Research Copilot UI       |  React dashboard with D3.js graphs, Recharts analytics
+---------------------------+
```

## Current Data Stats (2026-03-07)
- **Papers**: 326+
- **Entities**: 535+
- **Relationships**: 644+
- **Sources**: PubMed, PMC, bioRxiv, medRxiv, ClinicalTrials.gov

## Implemented Features

### Layer 1: Research Sources
- [x] PubMed E-utilities API (esearch, efetch)
- [x] PubMed Central (PMC) API
- [x] bioRxiv via Europe PMC API (PUBLISHER:bioRxiv filter)
- [x] medRxiv via Europe PMC API (PUBLISHER:medRxiv filter)
- [x] ClinicalTrials.gov API v2

### Layer 2: Ingestion Pipeline
- [x] Background ingestion via FastAPI BackgroundTasks
- [x] Pipeline status tracking endpoint `/api/pipeline/status`
- [x] Query-based ingestion `/api/papers/ingest` (all 5 sources)
- [x] Memory-safe batched processing with gc.collect()
- [x] Duplicate detection

### Layer 3: Document Processing
- [x] Entity extraction (drugs, diseases, genes, biomarkers, outcomes)
- [x] Relationship extraction (treats, associated_with, predicts)
- [x] Keyword matching and pattern-based NER

### Layer 4: Storage
- [x] ChromaDB vector embeddings for semantic search
- [x] MongoDB knowledge graph (entities, relationships collections)
- [x] Batch embedding with `/api/papers/embed`

### Layer 5: AI Reasoning
- [x] Multi-model support (GPT-5.2, GPT-4o, Claude Sonnet/Haiku, Gemini 3 Flash/Pro)
- [x] Context-aware responses with paper citations
- [x] Streaming responses via SSE

### UI/Visualization
- [x] D3.js interactive knowledge graph
- [x] Recharts trend analytics (timeline, pie, bar charts)
- [x] Collapsible sidebar navigation
- [x] Dark/light theme support

### Research Alerts
- [x] Create/Read/Update/Delete alerts
- [x] Toggle enable/disable alerts
- [x] Run alerts manually (ingests matching papers)
- [x] Unread matches tracking
- [x] Alert match notifications

## API Endpoints
- POST `/api/pipeline/ingest-all` - Background 5-layer ingestion
- GET `/api/pipeline/status` - Pipeline progress tracking
- POST `/api/papers/ingest` - Single source ingestion (all 5 sources)
- POST `/api/papers/embed` - Batch ChromaDB embedding
- POST `/api/search/semantic` - Vector similarity search
- POST `/api/graph/query` - Knowledge graph exploration
- GET `/api/trends/overview` - Research analytics
- POST `/api/chat/message` - AI reasoning with citations
- POST `/api/chat/stream` - Streaming AI responses
- POST `/api/alerts/create` - Create research alert
- GET `/api/alerts` - List user alerts
- POST `/api/alerts/{id}/run` - Run alert manually
- POST `/api/alerts/{id}/toggle` - Toggle alert
- DELETE `/api/alerts/{id}` - Delete alert

## Next Steps (P1)
1. Add GROBID PDF full-text parsing
2. Implement multi-agent AI reasoning (LangGraph)
3. Add evidence scoring and contradictory papers
4. Paper Workspace (save, collect, annotate)

## Known Issues
- bioRxiv API direct access unreachable from container; using Europe PMC as reliable alternative
- AI Reasoning is single LLM call, not multi-agent system yet
- Document Processing uses abstracts only (no full-text PDF parsing yet)
