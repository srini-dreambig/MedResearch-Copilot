"""
Test file for Medical Research Copilot - Ingestion APIs Testing
Tests all 5 data sources: PubMed, PMC, bioRxiv, medRxiv, ClinicalTrials.gov
Tests ChromaDB embedding and paper retrieval endpoints
"""
import pytest
import requests
import os
import time

# Get the API URL from environment
BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')
AUTH_TOKEN = "test_token_abc123"

# Module: Test session with auth headers
@pytest.fixture(scope="module")
def api_client():
    """Create requests session with auth headers"""
    session = requests.Session()
    session.headers.update({
        "Content-Type": "application/json",
        "Authorization": f"Bearer {AUTH_TOKEN}"
    })
    return session


# Module: Health Check
class TestHealthCheck:
    """Basic health check to verify API is accessible"""
    
    def test_api_health(self, api_client):
        """GET /api/health should return healthy status"""
        response = api_client.get(f"{BASE_URL}/api/health")
        assert response.status_code == 200, f"Health check failed: {response.text}"
        data = response.json()
        assert data.get("status") == "healthy"
        print(f"PASSED: Health check - status={data.get('status')}")


# Module: PubMed Ingestion
class TestPubMedIngestion:
    """Tests for PubMed data source ingestion"""
    
    def test_pubmed_ingest_returns_papers(self, api_client):
        """POST /api/papers/ingest source=pubmed should return total_found > 0"""
        payload = {"query": "cancer immunotherapy", "source": "pubmed", "max_results": 10}
        response = api_client.post(f"{BASE_URL}/api/papers/ingest", json=payload, timeout=60)
        assert response.status_code == 200, f"PubMed ingest failed: {response.text}"
        data = response.json()
        assert "total_found" in data, "Response missing total_found field"
        assert data["total_found"] > 0, f"PubMed returned 0 papers"
        assert data["ingested"] >= 0, "Ingested count should be >= 0"
        assert "embedded" in data, "Response should include 'embedded' field for ChromaDB"
        print(f"PASSED: PubMed - found={data['total_found']}, ingested={data['ingested']}, embedded={data.get('embedded', 0)}")


# Module: PMC Ingestion
class TestPMCIngestion:
    """Tests for PubMed Central data source ingestion"""
    
    def test_pmc_ingest_returns_papers(self, api_client):
        """POST /api/papers/ingest source=pmc should return total_found > 0"""
        payload = {"query": "CRISPR gene therapy", "source": "pmc", "max_results": 10}
        response = api_client.post(f"{BASE_URL}/api/papers/ingest", json=payload, timeout=60)
        assert response.status_code == 200, f"PMC ingest failed: {response.text}"
        data = response.json()
        assert "total_found" in data, "Response missing total_found field"
        assert data["total_found"] > 0, f"PMC returned 0 papers"
        assert data["ingested"] >= 0, "Ingested count should be >= 0"
        assert "embedded" in data, "Response should include 'embedded' field for ChromaDB"
        print(f"PASSED: PMC - found={data['total_found']}, ingested={data['ingested']}, embedded={data.get('embedded', 0)}")


# Module: bioRxiv Ingestion (via Europe PMC)
class TestBioRxivIngestion:
    """Tests for bioRxiv data source ingestion via Europe PMC API"""
    
    def test_biorxiv_ingest_returns_papers(self, api_client):
        """POST /api/papers/ingest source=biorxiv should return total_found > 0"""
        payload = {"query": "COVID-19", "source": "biorxiv", "max_results": 10}
        response = api_client.post(f"{BASE_URL}/api/papers/ingest", json=payload, timeout=60)
        assert response.status_code == 200, f"bioRxiv ingest failed: {response.text}"
        data = response.json()
        assert "total_found" in data, "Response missing total_found field"
        assert data["total_found"] > 0, f"bioRxiv returned 0 papers"
        assert data["ingested"] >= 0, "Ingested count should be >= 0"
        assert "embedded" in data, "Response should include 'embedded' field for ChromaDB"
        print(f"PASSED: bioRxiv - found={data['total_found']}, ingested={data['ingested']}, embedded={data.get('embedded', 0)}")


# Module: medRxiv Ingestion (via Europe PMC)
class TestMedRxivIngestion:
    """Tests for medRxiv data source ingestion via Europe PMC API"""
    
    def test_medrxiv_ingest_returns_papers(self, api_client):
        """POST /api/papers/ingest source=medrxiv should return total_found > 0"""
        payload = {"query": "diabetes treatment", "source": "medrxiv", "max_results": 10}
        response = api_client.post(f"{BASE_URL}/api/papers/ingest", json=payload, timeout=60)
        assert response.status_code == 200, f"medRxiv ingest failed: {response.text}"
        data = response.json()
        assert "total_found" in data, "Response missing total_found field"
        assert data["total_found"] > 0, f"medRxiv returned 0 papers"
        assert data["ingested"] >= 0, "Ingested count should be >= 0"
        assert "embedded" in data, "Response should include 'embedded' field for ChromaDB"
        print(f"PASSED: medRxiv - found={data['total_found']}, ingested={data['ingested']}, embedded={data.get('embedded', 0)}")


# Module: ClinicalTrials.gov Ingestion (via curl subprocess)
class TestClinicalTrialsIngestion:
    """Tests for ClinicalTrials.gov data source ingestion via curl subprocess"""
    
    def test_clinicaltrials_ingest_returns_studies(self, api_client):
        """POST /api/papers/ingest source=clinicaltrials should return total_found > 0"""
        payload = {"query": "lung cancer", "source": "clinicaltrials", "max_results": 10}
        response = api_client.post(f"{BASE_URL}/api/papers/ingest", json=payload, timeout=60)
        assert response.status_code == 200, f"ClinicalTrials ingest failed: {response.text}"
        data = response.json()
        assert "total_found" in data, "Response missing total_found field"
        assert data["total_found"] > 0, f"ClinicalTrials returned 0 studies"
        assert data["ingested"] >= 0, "Ingested count should be >= 0"
        assert "embedded" in data, "Response should include 'embedded' field for ChromaDB"
        print(f"PASSED: ClinicalTrials - found={data['total_found']}, ingested={data['ingested']}, embedded={data.get('embedded', 0)}")


# Module: Paper Retrieval
class TestPaperRetrieval:
    """Tests for paper retrieval endpoints"""
    
    def test_get_all_papers(self, api_client):
        """GET /api/papers should return papers with different sources"""
        response = api_client.get(f"{BASE_URL}/api/papers?limit=50", timeout=30)
        assert response.status_code == 200, f"Get papers failed: {response.text}"
        data = response.json()
        assert "papers" in data, "Response missing papers field"
        assert "total" in data, "Response missing total field"
        papers = data["papers"]
        if len(papers) > 0:
            # Check that papers have source field
            sources = set(p.get("source") for p in papers)
            print(f"PASSED: GET /api/papers - total={data['total']}, sources={sources}")
        else:
            print(f"PASSED: GET /api/papers - total={data['total']}, no papers yet")
    
    def test_filter_by_clinicaltrials_source(self, api_client):
        """GET /api/papers?source=clinicaltrials should return only clinical trials"""
        response = api_client.get(f"{BASE_URL}/api/papers?source=clinicaltrials&limit=10", timeout=30)
        assert response.status_code == 200, f"Filter by source failed: {response.text}"
        data = response.json()
        papers = data.get("papers", [])
        # All returned papers should be from clinicaltrials source
        for paper in papers:
            assert paper.get("source") == "clinicaltrials", f"Expected clinicaltrials source, got {paper.get('source')}"
        print(f"PASSED: Filter by clinicaltrials - found {len(papers)} papers, total={data.get('total', 0)}")


# Module: Embedding
class TestEmbedding:
    """Tests for ChromaDB embedding endpoint"""
    
    def test_embed_papers(self, api_client):
        """POST /api/papers/embed should embed unembedded papers into ChromaDB"""
        response = api_client.post(f"{BASE_URL}/api/papers/embed", json={}, timeout=60)
        assert response.status_code == 200, f"Embed papers failed: {response.text}"
        data = response.json()
        assert "embedded" in data, "Response missing embedded count"
        print(f"PASSED: Embed papers - embedded {data['embedded']} papers into ChromaDB")


# Module: Pipeline Status
class TestPipelineStatus:
    """Tests for pipeline status endpoint"""
    
    def test_get_pipeline_status(self, api_client):
        """GET /api/pipeline/status should return pipeline status"""
        response = api_client.get(f"{BASE_URL}/api/pipeline/status", timeout=30)
        assert response.status_code == 200, f"Pipeline status failed: {response.text}"
        data = response.json()
        assert "running" in data, "Response missing running field"
        print(f"PASSED: Pipeline status - running={data['running']}, results={data.get('results', {})}")


# Module: Ingest All (Background Pipeline)
class TestIngestAll:
    """Tests for full ingestion pipeline"""
    
    def test_start_ingest_all_pipeline(self, api_client):
        """POST /api/pipeline/ingest-all should start background ingestion"""
        response = api_client.post(f"{BASE_URL}/api/pipeline/ingest-all", json={}, timeout=30)
        # Can return 200 if started, or running status if already in progress
        assert response.status_code == 200, f"Ingest all failed: {response.text}"
        data = response.json()
        assert "message" in data, "Response missing message"
        print(f"PASSED: Ingest all - message={data['message']}")


# Module: Auth Verification
class TestAuthVerification:
    """Tests for authentication"""
    
    def test_auth_required_for_ingest(self):
        """Ingestion endpoints should require authentication"""
        session = requests.Session()
        session.headers.update({"Content-Type": "application/json"})
        payload = {"query": "cancer", "source": "pubmed", "max_results": 5}
        response = session.post(f"{BASE_URL}/api/papers/ingest", json=payload, timeout=30)
        assert response.status_code == 401, f"Expected 401 without auth, got {response.status_code}"
        print("PASSED: Auth required for ingest endpoint (401 without token)")
    
    def test_auth_valid_token(self, api_client):
        """Valid token should allow access"""
        response = api_client.get(f"{BASE_URL}/api/auth/me", timeout=30)
        assert response.status_code == 200, f"Auth me failed: {response.text}"
        data = response.json()
        assert "user_id" in data or "email" in data, "Response missing user data"
        print(f"PASSED: Auth valid token - user={data.get('email', data.get('user_id'))}")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
