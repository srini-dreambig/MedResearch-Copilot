# Medical Research Copilot Platform - PRD

## 5-Layer Architecture Implementation

```
┌─────────────────────────┐
│   Research Sources      │  Layer 1: PubMed, PMC, bioRxiv, medRxiv, ClinicalTrials.gov
└────────────┬────────────┘
             ▼
┌─────────────────────────┐
│  Ingestion Pipeline     │  Layer 2: Batch processing, metadata extraction
└────────────┬────────────┘
             ▼
┌─────────────────────────┐
│ Document Processing     │  Layer 3: NLP entity extraction (drugs, diseases, genes, biomarkers)
└────────────┬────────────┘
             ▼
┌──────────┬──────────────┐
│ Vector DB│Knowledge Graph│  Layer 4: ChromaDB + MongoDB graph storage
└────┬─────┴──────┬───────┘
     └─────┬──────┘
           ▼
┌─────────────────────────┐
│ AI Reasoning Layer      │  Layer 5: Multi-model LLM (GPT-5.2, Claude, Gemini) + Agents
└────────────┬────────────┘
             ▼
┌─────────────────────────┐
│ Research Copilot UI     │  React dashboard with D3.js graphs, Recharts analytics
└─────────────────────────┘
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
- [x] bioRxiv API
- [x] medRxiv API
- [x] ClinicalTrials.gov API v2

### Layer 2: Ingestion Pipeline
- [x] Batch ingestion endpoint `/api/pipeline/ingest-all`
- [x] Query-based ingestion `/api/papers/ingest`
- [x] Metadata extraction (title, authors, abstract, DOI, keywords)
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

## API Endpoints
- POST `/api/pipeline/ingest-all` - Master 5-layer ingestion
- POST `/api/papers/ingest` - Single source ingestion
- POST `/api/papers/embed` - Batch ChromaDB embedding
- POST `/api/search/semantic` - Vector similarity search
- POST `/api/graph/query` - Knowledge graph exploration
- GET `/api/trends/overview` - Research analytics
- POST `/api/chat/message` - AI reasoning with citations
- POST `/api/chat/stream` - Streaming AI responses

## Next Steps
1. Add PDF full-text parsing (GROBID)
2. Implement research alerts/notifications
3. Add collaborative features
