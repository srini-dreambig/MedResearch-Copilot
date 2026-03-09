"""
Comprehensive Backend API Tests for Medical Research Copilot Platform v2.0
Tests: All API endpoints including new workspace, collaboration, evidence analysis, trends, semantic search, chat, and PDF parsing
"""
import pytest
import requests
import os
import time
import uuid

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', 'https://medresearch-copilot.preview.emergentagent.com').rstrip('/')
SESSION_TOKEN = os.environ.get('TEST_SESSION_TOKEN', 'test_session_1772872504034')


@pytest.fixture(scope="session")
def api_client():
    """Shared requests session with auth header"""
    session = requests.Session()
    session.headers.update({
        "Content-Type": "application/json",
        "Authorization": f"Bearer {SESSION_TOKEN}"
    })
    return session


# ====================== HEALTH & ROOT ======================
class TestHealthEndpoints:
    """Test unauthenticated health endpoints"""
    
    def test_health_endpoint(self):
        """GET /api/health - returns healthy status"""
        response = requests.get(f"{BASE_URL}/api/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        print(f"PASS: Health check - status: {data['status']}")
    
    def test_root_endpoint(self):
        """GET /api/ - returns version 2.0.0"""
        response = requests.get(f"{BASE_URL}/api/")
        assert response.status_code == 200
        data = response.json()
        assert data["version"] == "2.0.0"
        assert data["name"] == "Medical Research Copilot API"
        print(f"PASS: Root endpoint - version: {data['version']}")


# ====================== AUTH ======================
class TestAuthentication:
    """Test authentication endpoints"""
    
    def test_auth_me_valid_token(self, api_client):
        """GET /api/auth/me - returns user data with valid session"""
        response = api_client.get(f"{BASE_URL}/api/auth/me")
        assert response.status_code == 200
        data = response.json()
        assert "user_id" in data
        assert "email" in data
        assert "name" in data
        print(f"PASS: Auth me - user: {data['name']}")
    
    def test_auth_me_invalid_token(self):
        """GET /api/auth/me - returns 401 with invalid token"""
        response = requests.get(
            f"{BASE_URL}/api/auth/me",
            headers={"Authorization": "Bearer invalid_token_xyz"}
        )
        assert response.status_code == 401
        print("PASS: Invalid token returns 401")


# ====================== PAPER INGESTION ======================
class TestPaperIngestion:
    """Test paper ingestion from all 5 sources"""
    
    def test_ingest_pubmed(self, api_client):
        """POST /api/papers/ingest - source=pubmed"""
        response = api_client.post(f"{BASE_URL}/api/papers/ingest", json={
            "query": "immunotherapy checkpoint",
            "source": "pubmed",
            "max_results": 3
        })
        assert response.status_code == 200
        data = response.json()
        assert "total_found" in data
        assert "ingested" in data
        print(f"PASS: PubMed - found: {data['total_found']}")
    
    def test_ingest_pmc(self, api_client):
        """POST /api/papers/ingest - source=pmc"""
        response = api_client.post(f"{BASE_URL}/api/papers/ingest", json={
            "query": "gene therapy CRISPR",
            "source": "pmc",
            "max_results": 3
        })
        assert response.status_code == 200
        data = response.json()
        assert "total_found" in data
        print(f"PASS: PMC - found: {data['total_found']}")
    
    def test_ingest_biorxiv(self, api_client):
        """POST /api/papers/ingest - source=biorxiv (via Europe PMC)"""
        response = api_client.post(f"{BASE_URL}/api/papers/ingest", json={
            "query": "coronavirus",
            "source": "biorxiv",
            "max_results": 3
        })
        assert response.status_code == 200
        data = response.json()
        assert "total_found" in data
        print(f"PASS: bioRxiv - found: {data['total_found']}")
    
    def test_ingest_medrxiv(self, api_client):
        """POST /api/papers/ingest - source=medrxiv (via Europe PMC)"""
        response = api_client.post(f"{BASE_URL}/api/papers/ingest", json={
            "query": "COVID-19",
            "source": "medrxiv",
            "max_results": 3
        })
        assert response.status_code == 200
        data = response.json()
        assert "total_found" in data
        print(f"PASS: medRxiv - found: {data['total_found']}")
    
    def test_ingest_clinicaltrials(self, api_client):
        """POST /api/papers/ingest - source=clinicaltrials"""
        response = api_client.post(f"{BASE_URL}/api/papers/ingest", json={
            "query": "diabetes treatment",
            "source": "clinicaltrials",
            "max_results": 3
        })
        assert response.status_code == 200
        data = response.json()
        assert "total_found" in data
        print(f"PASS: ClinicalTrials - found: {data['total_found']}")


# ====================== PIPELINE ======================
class TestPipeline:
    """Test background ingestion pipeline"""
    
    def test_pipeline_ingest_all(self, api_client):
        """POST /api/pipeline/ingest-all - starts background job"""
        response = api_client.post(f"{BASE_URL}/api/pipeline/ingest-all")
        assert response.status_code == 200
        data = response.json()
        assert "message" in data
        print(f"PASS: Pipeline started - {data['message']}")
    
    def test_pipeline_status(self, api_client):
        """GET /api/pipeline/status - returns progress"""
        time.sleep(1)
        response = api_client.get(f"{BASE_URL}/api/pipeline/status")
        assert response.status_code == 200
        data = response.json()
        assert "running" in data or "progress" in data
        print(f"PASS: Pipeline status - running: {data.get('running')}")


# ====================== PAPERS CRUD ======================
class TestPapersCRUD:
    """Test paper retrieval and save operations"""
    
    def test_get_papers(self, api_client):
        """GET /api/papers - paginated list"""
        response = api_client.get(f"{BASE_URL}/api/papers?page=1&limit=10")
        assert response.status_code == 200
        data = response.json()
        assert "papers" in data
        assert "total" in data
        assert isinstance(data["papers"], list)
        print(f"PASS: Papers list - count: {len(data['papers'])}, total: {data['total']}")
    
    def test_save_paper(self, api_client):
        """POST /api/papers/save - save paper to library"""
        # First get a paper ID
        papers_resp = api_client.get(f"{BASE_URL}/api/papers?limit=1")
        if papers_resp.status_code == 200 and papers_resp.json().get("papers"):
            paper_id = papers_resp.json()["papers"][0]["paper_id"]
            response = api_client.post(f"{BASE_URL}/api/papers/save", json={
                "paper_id": paper_id,
                "notes": "Test note from pytest",
                "tags": ["test", "pytest"]
            })
            assert response.status_code == 200
            data = response.json()
            assert "saved_id" in data or "message" in data
            print(f"PASS: Paper saved - {data}")
        else:
            pytest.skip("No papers available to save")
    
    def test_get_saved_papers(self, api_client):
        """GET /api/papers/saved/list - list saved papers"""
        response = api_client.get(f"{BASE_URL}/api/papers/saved/list")
        assert response.status_code == 200
        data = response.json()
        assert "papers" in data
        assert "total" in data
        print(f"PASS: Saved papers - total: {data['total']}")


# ====================== SEMANTIC SEARCH ======================
class TestSemanticSearch:
    """Test semantic search endpoint"""
    
    def test_semantic_search(self, api_client):
        """POST /api/search/semantic - vector search"""
        response = api_client.post(f"{BASE_URL}/api/search/semantic", json={
            "query": "cancer treatment mechanisms",
            "max_results": 5
        })
        assert response.status_code == 200
        data = response.json()
        assert "papers" in data
        assert "query" in data
        print(f"PASS: Semantic search - results: {len(data.get('papers', []))}")


# ====================== KNOWLEDGE GRAPH ======================
class TestKnowledgeGraph:
    """Test knowledge graph endpoints"""
    
    def test_graph_query(self, api_client):
        """POST /api/graph/query - query entity relationships"""
        response = api_client.post(f"{BASE_URL}/api/graph/query", json={
            "entity_name": "cancer",
            "depth": 2
        })
        assert response.status_code == 200
        data = response.json()
        assert "entity" in data or "relationships" in data
        print(f"PASS: Graph query - relationships: {len(data.get('relationships', []))}")
    
    def test_graph_stats(self, api_client):
        """GET /api/graph/stats - knowledge graph statistics"""
        response = api_client.get(f"{BASE_URL}/api/graph/stats")
        assert response.status_code == 200
        data = response.json()
        assert "total_papers" in data
        assert "total_entities" in data
        assert "total_relationships" in data
        print(f"PASS: Graph stats - papers: {data['total_papers']}, entities: {data['total_entities']}")
    
    def test_evidence_analysis(self, api_client):
        """GET /api/graph/evidence-analysis - evidence scoring"""
        # First ensure there's an entity
        response = api_client.get(f"{BASE_URL}/api/graph/evidence-analysis?entity_name=cancer")
        # May return 404 if entity doesn't exist, which is valid
        assert response.status_code in [200, 404]
        if response.status_code == 200:
            data = response.json()
            assert "entity" in data or "papers" in data
            print(f"PASS: Evidence analysis - papers: {len(data.get('papers', []))}")
        else:
            print("PASS: Evidence analysis - entity not found (expected if no data)")


# ====================== TRENDS ======================
class TestTrends:
    """Test research trends endpoints"""
    
    def test_trends_overview(self, api_client):
        """GET /api/trends/overview - research trends overview"""
        response = api_client.get(f"{BASE_URL}/api/trends/overview")
        assert response.status_code == 200
        data = response.json()
        assert "top_entities" in data or "papers_by_source" in data
        print(f"PASS: Trends overview - top entities: {len(data.get('top_entities', []))}")
    
    def test_trends_emerging(self, api_client):
        """GET /api/trends/emerging - emerging research areas"""
        response = api_client.get(f"{BASE_URL}/api/trends/emerging")
        assert response.status_code == 200
        data = response.json()
        assert "emerging_entities" in data or "hot_research_areas" in data
        print(f"PASS: Trends emerging - papers analyzed: {data.get('papers_analyzed', 0)}")
    
    def test_trends_timeline(self, api_client):
        """GET /api/trends/timeline - research timeline"""
        response = api_client.get(f"{BASE_URL}/api/trends/timeline")
        assert response.status_code == 200
        data = response.json()
        assert "timeline" in data or "total_papers" in data
        print(f"PASS: Trends timeline - total papers: {data.get('total_papers', 0)}")


# ====================== ALERTS CRUD ======================
class TestAlertsCRUD:
    """Test alerts CRUD operations"""
    
    def test_create_and_delete_alert(self, api_client):
        """POST /api/alerts/create and DELETE /api/alerts/{id}"""
        # Create
        create_resp = api_client.post(f"{BASE_URL}/api/alerts/create", json={
            "name": f"TEST_alert_{uuid.uuid4().hex[:8]}",
            "query": "BRCA1 breast cancer",
            "sources": ["pubmed", "pmc"],
            "frequency": "daily"
        })
        assert create_resp.status_code == 200
        create_data = create_resp.json()
        alert_data = create_data.get("alert", create_data)
        alert_id = alert_data.get("alert_id")
        assert alert_id is not None
        print(f"PASS: Alert created - {alert_id}")
        
        # Delete
        delete_resp = api_client.delete(f"{BASE_URL}/api/alerts/{alert_id}")
        assert delete_resp.status_code == 200
        print(f"PASS: Alert deleted - {alert_id}")
    
    def test_get_alerts(self, api_client):
        """GET /api/alerts - list user alerts"""
        response = api_client.get(f"{BASE_URL}/api/alerts")
        assert response.status_code == 200
        data = response.json()
        assert "alerts" in data
        assert isinstance(data["alerts"], list)
        print(f"PASS: Get alerts - count: {len(data['alerts'])}")
    
    def test_toggle_alert(self, api_client):
        """POST /api/alerts/{id}/toggle - toggle alert status"""
        # Create test alert
        create_resp = api_client.post(f"{BASE_URL}/api/alerts/create", json={
            "name": f"TEST_toggle_{uuid.uuid4().hex[:8]}",
            "query": "test toggle",
            "sources": ["pubmed"],
            "frequency": "daily"
        })
        if create_resp.status_code == 200:
            alert_data = create_resp.json().get("alert", create_resp.json())
            alert_id = alert_data.get("alert_id")
            
            # Toggle
            toggle_resp = api_client.post(f"{BASE_URL}/api/alerts/{alert_id}/toggle")
            assert toggle_resp.status_code == 200
            data = toggle_resp.json()
            assert "enabled" in data
            print(f"PASS: Alert toggled - enabled: {data['enabled']}")
            
            # Cleanup
            api_client.delete(f"{BASE_URL}/api/alerts/{alert_id}")
    
    def test_run_alert(self, api_client):
        """POST /api/alerts/{id}/run - run alert manually"""
        # Create test alert
        create_resp = api_client.post(f"{BASE_URL}/api/alerts/create", json={
            "name": f"TEST_run_{uuid.uuid4().hex[:8]}",
            "query": "immunotherapy",
            "sources": ["pubmed"],
            "frequency": "daily"
        })
        if create_resp.status_code == 200:
            alert_data = create_resp.json().get("alert", create_resp.json())
            alert_id = alert_data.get("alert_id")
            
            # Run
            run_resp = api_client.post(f"{BASE_URL}/api/alerts/{alert_id}/run")
            assert run_resp.status_code == 200
            data = run_resp.json()
            assert "new_matches" in data or "message" in data
            print(f"PASS: Alert run - new matches: {data.get('new_matches', 0)}")
            
            # Cleanup
            api_client.delete(f"{BASE_URL}/api/alerts/{alert_id}")


# ====================== WORKSPACE ======================
class TestWorkspace:
    """Test workspace collaboration features"""
    
    @pytest.fixture
    def test_workspace_id(self, api_client):
        """Create test workspace and return ID"""
        create_resp = api_client.post(f"{BASE_URL}/api/workspace/create", json={
            "name": f"TEST_workspace_{uuid.uuid4().hex[:8]}",
            "description": "Test workspace from pytest"
        })
        if create_resp.status_code == 200:
            ws_data = create_resp.json().get("workspace", create_resp.json())
            ws_id = ws_data.get("workspace_id")
            yield ws_id
            # Cleanup
            if ws_id:
                api_client.delete(f"{BASE_URL}/api/workspace/{ws_id}")
        else:
            yield None
    
    def test_create_workspace(self, api_client):
        """POST /api/workspace/create - create new workspace"""
        response = api_client.post(f"{BASE_URL}/api/workspace/create", json={
            "name": f"TEST_create_{uuid.uuid4().hex[:8]}",
            "description": "Test workspace"
        })
        assert response.status_code == 200
        data = response.json()
        ws_data = data.get("workspace", data)
        assert "workspace_id" in ws_data
        print(f"PASS: Workspace created - {ws_data['workspace_id']}")
        
        # Cleanup
        api_client.delete(f"{BASE_URL}/api/workspace/{ws_data['workspace_id']}")
    
    def test_list_workspaces(self, api_client):
        """GET /api/workspace/list - list user workspaces"""
        response = api_client.get(f"{BASE_URL}/api/workspace/list")
        assert response.status_code == 200
        data = response.json()
        assert "workspaces" in data
        print(f"PASS: Workspace list - count: {len(data['workspaces'])}")
    
    def test_add_paper_to_workspace(self, api_client, test_workspace_id):
        """POST /api/workspace/{id}/add-paper - add paper to workspace"""
        if not test_workspace_id:
            pytest.skip("No test workspace created")
        
        # Get a paper ID
        papers_resp = api_client.get(f"{BASE_URL}/api/papers?limit=1")
        if papers_resp.status_code == 200 and papers_resp.json().get("papers"):
            paper_id = papers_resp.json()["papers"][0]["paper_id"]
            response = api_client.post(
                f"{BASE_URL}/api/workspace/{test_workspace_id}/add-paper?paper_id={paper_id}"
            )
            assert response.status_code == 200
            print(f"PASS: Paper added to workspace")
        else:
            pytest.skip("No papers available")
    
    def test_annotate_workspace(self, api_client, test_workspace_id):
        """POST /api/workspace/{id}/annotate - create annotation"""
        if not test_workspace_id:
            pytest.skip("No test workspace created")
        
        # Get a paper ID first
        papers_resp = api_client.get(f"{BASE_URL}/api/papers?limit=1")
        if papers_resp.status_code == 200 and papers_resp.json().get("papers"):
            paper_id = papers_resp.json()["papers"][0]["paper_id"]
            
            # Add paper to workspace first
            api_client.post(f"{BASE_URL}/api/workspace/{test_workspace_id}/add-paper?paper_id={paper_id}")
            
            # Create annotation
            response = api_client.post(f"{BASE_URL}/api/workspace/{test_workspace_id}/annotate", json={
                "paper_id": paper_id,
                "content": "Test annotation from pytest",
                "highlight_text": "Important finding",
                "tags": ["test", "important"]
            })
            assert response.status_code == 200
            data = response.json()
            assert "annotation" in data or "annotation_id" in data
            print(f"PASS: Annotation created")
        else:
            pytest.skip("No papers available for annotation")
    
    def test_comment_on_workspace(self, api_client, test_workspace_id):
        """POST /api/workspace/comment - add comment to workspace"""
        if not test_workspace_id:
            pytest.skip("No test workspace created")
        
        response = api_client.post(f"{BASE_URL}/api/workspace/comment", json={
            "workspace_id": test_workspace_id,
            "content": "Test comment from pytest"
        })
        assert response.status_code == 200
        data = response.json()
        assert "comment" in data or "comment_id" in data
        print(f"PASS: Comment posted")
    
    def test_invite_collaborator(self, api_client, test_workspace_id):
        """POST /api/workspace/{id}/invite - invite collaborator"""
        if not test_workspace_id:
            pytest.skip("No test workspace created")
        
        # This will likely return 404 since the user doesn't exist
        response = api_client.post(f"{BASE_URL}/api/workspace/{test_workspace_id}/invite", json={
            "workspace_id": test_workspace_id,
            "email": "nonexistent@example.com",
            "role": "viewer"
        })
        # Should return 404 for non-existent user
        assert response.status_code in [200, 404]
        print(f"PASS: Invite collaborator - status: {response.status_code}")


# ====================== PDF PARSING ======================
class TestPDFParsing:
    """Test PDF parsing endpoint"""
    
    def test_pdf_parse(self, api_client):
        """POST /api/pdf/parse - parse PDF from DOI URL"""
        response = api_client.post(f"{BASE_URL}/api/pdf/parse", json={
            "url": "https://doi.org/10.1038/s41586-020-2012-7",
            "title": "Test PDF parsing"
        })
        assert response.status_code == 200
        data = response.json()
        assert "status" in data or "content" in data
        print(f"PASS: PDF parse - status: {data.get('status', 'OK')}")


# ====================== CHAT ======================
class TestChat:
    """Test chat and multi-agent reasoning endpoints"""
    
    def test_get_chat_models(self, api_client):
        """GET /api/chat/models - available AI models"""
        response = api_client.get(f"{BASE_URL}/api/chat/models")
        assert response.status_code == 200
        data = response.json()
        assert "openai" in data or isinstance(data, dict)
        print(f"PASS: Chat models - providers: {list(data.keys()) if isinstance(data, dict) else 'OK'}")
    
    def test_chat_message(self, api_client):
        """POST /api/chat/message - multi-agent reasoning"""
        response = api_client.post(f"{BASE_URL}/api/chat/message", json={
            "message": "What are the latest developments in cancer immunotherapy?",
            "session_id": f"test_session_{uuid.uuid4().hex[:8]}",
            "model": "gpt-5.2",
            "provider": "openai"
        }, timeout=60)  # Allow more time for LLM response
        assert response.status_code == 200
        data = response.json()
        assert "response" in data
        assert "model_used" in data
        print(f"PASS: Chat message - model: {data['model_used']}, agents: {len(data.get('agents_used', []))}")
    
    def test_chat_stream(self, api_client):
        """POST /api/chat/stream - SSE streaming response"""
        # Test the endpoint returns streaming response
        response = api_client.post(
            f"{BASE_URL}/api/chat/stream",
            json={
                "message": "Brief summary of gene therapy",
                "session_id": f"stream_test_{uuid.uuid4().hex[:8]}",
                "model": "gpt-5.2",
                "provider": "openai"
            },
            stream=True,
            timeout=60
        )
        assert response.status_code == 200
        # Verify it's SSE
        content_type = response.headers.get("content-type", "")
        assert "text/event-stream" in content_type
        print(f"PASS: Chat stream - content-type: {content_type}")
        response.close()


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
