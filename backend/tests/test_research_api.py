"""
Backend API Tests for Medical Research Copilot Platform
Tests: Paper ingestion (PubMed, PMC, bioRxiv, medRxiv, ClinicalTrials), Pipeline, Alerts CRUD
"""
import pytest
import requests
import os
import time

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', 'https://medresearch-copilot.preview.emergentagent.com').rstrip('/')
SESSION_TOKEN = os.environ.get('TEST_SESSION_TOKEN', 'test_session_1772871277534')


@pytest.fixture(scope="session")
def api_client():
    """Shared requests session with auth header"""
    session = requests.Session()
    session.headers.update({
        "Content-Type": "application/json",
        "Authorization": f"Bearer {SESSION_TOKEN}"
    })
    return session


class TestHealthEndpoints:
    """Test unauthenticated health endpoints"""
    
    def test_health_endpoint(self):
        """Test GET /api/health returns healthy status"""
        response = requests.get(f"{BASE_URL}/api/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert "timestamp" in data
        print(f"PASS: Health check - {data}")
    
    def test_root_endpoint(self):
        """Test GET /api/ returns API info"""
        response = requests.get(f"{BASE_URL}/api/")
        assert response.status_code == 200
        data = response.json()
        assert "message" in data
        assert "version" in data
        print(f"PASS: Root endpoint - {data}")


class TestAuthentication:
    """Test authentication endpoints"""
    
    def test_auth_me_valid_token(self, api_client):
        """Test GET /api/auth/me with valid session token"""
        response = api_client.get(f"{BASE_URL}/api/auth/me")
        assert response.status_code == 200
        data = response.json()
        assert "user_id" in data
        assert "email" in data
        assert "name" in data
        print(f"PASS: Auth me - user_id: {data['user_id']}")
    
    def test_auth_me_invalid_token(self):
        """Test GET /api/auth/me with invalid token returns 401"""
        response = requests.get(
            f"{BASE_URL}/api/auth/me",
            headers={"Authorization": "Bearer invalid_token_12345"}
        )
        assert response.status_code == 401
        print("PASS: Invalid token returns 401")


class TestPaperIngestion:
    """Test paper ingestion from all 5 data sources"""
    
    def test_ingest_pubmed(self, api_client):
        """Test POST /api/papers/ingest with source=pubmed"""
        response = api_client.post(f"{BASE_URL}/api/papers/ingest", json={
            "query": "cancer immunotherapy",
            "source": "pubmed",
            "max_results": 5
        })
        assert response.status_code == 200
        data = response.json()
        assert "total_found" in data
        assert "ingested" in data
        assert data["total_found"] >= 0
        print(f"PASS: PubMed ingestion - found: {data['total_found']}, ingested: {data['ingested']}")
    
    def test_ingest_pmc(self, api_client):
        """Test POST /api/papers/ingest with source=pmc"""
        response = api_client.post(f"{BASE_URL}/api/papers/ingest", json={
            "query": "CRISPR gene therapy",
            "source": "pmc",
            "max_results": 5
        })
        assert response.status_code == 200
        data = response.json()
        assert "total_found" in data
        assert "ingested" in data
        assert data["total_found"] >= 0
        print(f"PASS: PMC ingestion - found: {data['total_found']}, ingested: {data['ingested']}")
    
    def test_ingest_biorxiv(self, api_client):
        """Test POST /api/papers/ingest with source=biorxiv - uses Europe PMC API"""
        response = api_client.post(f"{BASE_URL}/api/papers/ingest", json={
            "query": "SARS-CoV-2",
            "source": "biorxiv",
            "max_results": 5
        })
        assert response.status_code == 200
        data = response.json()
        assert "total_found" in data
        assert "ingested" in data
        # bioRxiv should return papers via Europe PMC
        print(f"PASS: bioRxiv ingestion - found: {data['total_found']}, ingested: {data['ingested']}")
    
    def test_ingest_medrxiv(self, api_client):
        """Test POST /api/papers/ingest with source=medrxiv - uses Europe PMC API"""
        response = api_client.post(f"{BASE_URL}/api/papers/ingest", json={
            "query": "COVID-19 vaccine",
            "source": "medrxiv",
            "max_results": 5
        })
        assert response.status_code == 200
        data = response.json()
        assert "total_found" in data
        assert "ingested" in data
        # medRxiv should return papers via Europe PMC
        print(f"PASS: medRxiv ingestion - found: {data['total_found']}, ingested: {data['ingested']}")
    
    def test_ingest_clinicaltrials(self, api_client):
        """Test POST /api/papers/ingest with source=clinicaltrials"""
        response = api_client.post(f"{BASE_URL}/api/papers/ingest", json={
            "query": "diabetes mellitus",
            "source": "clinicaltrials",
            "max_results": 5
        })
        assert response.status_code == 200
        data = response.json()
        assert "total_found" in data
        assert "ingested" in data
        assert data["total_found"] >= 0
        print(f"PASS: ClinicalTrials ingestion - found: {data['total_found']}, ingested: {data['ingested']}")


class TestBackgroundPipeline:
    """Test background ingestion pipeline endpoints"""
    
    def test_pipeline_ingest_all(self, api_client):
        """Test POST /api/pipeline/ingest-all starts background pipeline"""
        response = api_client.post(f"{BASE_URL}/api/pipeline/ingest-all")
        assert response.status_code == 200
        data = response.json()
        assert "message" in data
        assert "status" in data or "queries" in data
        # Should return immediately with running status
        print(f"PASS: Pipeline started - {data['message']}")
    
    def test_pipeline_status(self, api_client):
        """Test GET /api/pipeline/status returns progress info"""
        # Give a moment for the pipeline to start
        time.sleep(2)
        
        response = api_client.get(f"{BASE_URL}/api/pipeline/status")
        assert response.status_code == 200
        data = response.json()
        # Should have status info
        assert "running" in data or "progress" in data or "total_ingested" in data
        print(f"PASS: Pipeline status - running: {data.get('running')}, progress: {data.get('progress')}")


class TestAlertsCRUD:
    """Test Alerts CRUD operations"""
    
    @pytest.fixture
    def test_alert_id(self, api_client):
        """Create a test alert and return its ID for other tests"""
        response = api_client.post(f"{BASE_URL}/api/alerts/create", json={
            "name": "TEST_alert_cancer_research",
            "query": "cancer immunotherapy",
            "sources": ["pubmed", "pmc", "biorxiv", "medrxiv"],
            "frequency": "daily"
        })
        if response.status_code == 200:
            data = response.json()
            alert_data = data.get("alert", data)
            alert_id = alert_data.get("alert_id")
            yield alert_id
            # Cleanup
            if alert_id:
                api_client.delete(f"{BASE_URL}/api/alerts/{alert_id}")
        else:
            yield None
    
    def test_create_alert(self, api_client):
        """Test POST /api/alerts/create"""
        response = api_client.post(f"{BASE_URL}/api/alerts/create", json={
            "name": "TEST_pytest_alert",
            "query": "KRAS lung cancer",
            "sources": ["pubmed", "biorxiv"],
            "frequency": "weekly"
        })
        assert response.status_code == 200
        data = response.json()
        # Alert is nested under 'alert' key
        assert "alert" in data or "alert_id" in data
        alert_data = data.get("alert", data)
        assert "alert_id" in alert_data
        assert alert_data["name"] == "TEST_pytest_alert"
        print(f"PASS: Alert created - alert_id: {alert_data['alert_id']}")
        
        # Cleanup
        alert_id = alert_data["alert_id"]
        api_client.delete(f"{BASE_URL}/api/alerts/{alert_id}")
    
    def test_get_alerts(self, api_client):
        """Test GET /api/alerts returns list of alerts"""
        response = api_client.get(f"{BASE_URL}/api/alerts")
        assert response.status_code == 200
        data = response.json()
        assert "alerts" in data
        assert isinstance(data["alerts"], list)
        print(f"PASS: Get alerts - count: {len(data['alerts'])}")
    
    def test_toggle_alert(self, api_client, test_alert_id):
        """Test POST /api/alerts/{id}/toggle"""
        if not test_alert_id:
            pytest.skip("No test alert created")
        
        response = api_client.post(f"{BASE_URL}/api/alerts/{test_alert_id}/toggle")
        assert response.status_code == 200
        data = response.json()
        assert "enabled" in data
        print(f"PASS: Toggle alert - enabled: {data['enabled']}")
    
    def test_delete_alert(self, api_client):
        """Test DELETE /api/alerts/{id}"""
        # First create an alert
        create_response = api_client.post(f"{BASE_URL}/api/alerts/create", json={
            "name": "TEST_to_delete",
            "query": "test delete",
            "sources": ["pubmed"],
            "frequency": "daily"
        })
        assert create_response.status_code == 200
        create_data = create_response.json()
        alert_data = create_data.get("alert", create_data)
        alert_id = alert_data["alert_id"]
        
        # Then delete it
        delete_response = api_client.delete(f"{BASE_URL}/api/alerts/{alert_id}")
        assert delete_response.status_code == 200
        print(f"PASS: Alert deleted - {alert_id}")
        
        # Verify it's deleted
        get_response = api_client.get(f"{BASE_URL}/api/alerts/{alert_id}")
        assert get_response.status_code == 404


class TestUnreadMatches:
    """Test alert matches endpoints"""
    
    def test_get_unread_matches(self, api_client):
        """Test GET /api/alerts/matches/unread returns count"""
        response = api_client.get(f"{BASE_URL}/api/alerts/matches/unread")
        assert response.status_code == 200
        data = response.json()
        assert "unread_count" in data
        assert isinstance(data["unread_count"], int)
        print(f"PASS: Unread matches - count: {data['unread_count']}")


class TestPaperOperations:
    """Test paper retrieval operations"""
    
    def test_get_papers(self, api_client):
        """Test GET /api/papers returns paginated papers"""
        response = api_client.get(f"{BASE_URL}/api/papers")
        assert response.status_code == 200
        data = response.json()
        assert "papers" in data
        assert "total" in data
        assert isinstance(data["papers"], list)
        print(f"PASS: Get papers - count: {len(data['papers'])}, total: {data['total']}")
    
    def test_embed_papers(self, api_client):
        """Test POST /api/papers/embed embeds papers for search"""
        response = api_client.post(f"{BASE_URL}/api/papers/embed")
        assert response.status_code == 200
        data = response.json()
        assert "embedded" in data or "message" in data
        print(f"PASS: Embed papers - {data}")


class TestKnowledgeGraph:
    """Test knowledge graph endpoints"""
    
    def test_graph_stats(self, api_client):
        """Test GET /api/graph/stats returns statistics"""
        response = api_client.get(f"{BASE_URL}/api/graph/stats")
        assert response.status_code == 200
        data = response.json()
        assert "total_papers" in data
        assert "total_entities" in data
        assert "total_relationships" in data
        print(f"PASS: Graph stats - papers: {data['total_papers']}, entities: {data['total_entities']}")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
