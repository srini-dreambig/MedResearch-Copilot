import httpx
import logging
import xml.etree.ElementTree as ET
import asyncio
import json as json_lib
from typing import List, Dict

logger = logging.getLogger(__name__)


async def fetch_pubmed_papers(query: str, max_results: int = 50) -> List[Dict]:
    papers = []
    base_url = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils"
    async with httpx.AsyncClient(timeout=30.0) as http_client:
        search_resp = await http_client.get(f"{base_url}/esearch.fcgi", params={
            "db": "pubmed", "term": query, "retmax": max_results, "retmode": "json"
        })
        if search_resp.status_code != 200:
            return papers
        pmids = search_resp.json().get("esearchresult", {}).get("idlist", [])
        if not pmids:
            return papers

        fetch_resp = await http_client.get(f"{base_url}/efetch.fcgi", params={
            "db": "pubmed", "id": ",".join(pmids), "rettype": "abstract", "retmode": "xml"
        })
        if fetch_resp.status_code != 200:
            return papers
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
                    "source": "pubmed", "external_id": pmid, "title": title,
                    "authors": authors, "abstract": abstract, "journal": journal,
                    "publication_date": pub_date, "doi": doi,
                    "url": f"https://pubmed.ncbi.nlm.nih.gov/{pmid}/", "keywords": keywords
                })
        except ET.ParseError as e:
            logger.error(f"XML parse error: {e}")
    return papers


async def fetch_pmc_papers(query: str, max_results: int = 50) -> List[Dict]:
    papers = []
    base_url = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils"
    async with httpx.AsyncClient(timeout=60.0) as http_client:
        search_resp = await http_client.get(f"{base_url}/esearch.fcgi", params={
            "db": "pmc", "term": f"{query}[Title/Abstract]", "retmax": max_results, "retmode": "json"
        })
        if search_resp.status_code != 200:
            return papers
        pmcids = search_resp.json().get("esearchresult", {}).get("idlist", [])
        if not pmcids:
            return papers
        summary_resp = await http_client.get(f"{base_url}/esummary.fcgi", params={
            "db": "pmc", "id": ",".join(pmcids), "retmode": "json"
        })
        if summary_resp.status_code != 200:
            return papers
        results = summary_resp.json().get("result", {})
        for pmcid in pmcids:
            if pmcid in results:
                article = results[pmcid]
                authors = [a.get("name", "") for a in article.get("authors", []) if a.get("name")]
                papers.append({
                    "source": "pmc", "external_id": f"PMC{pmcid}", "title": article.get("title", ""),
                    "authors": authors, "abstract": article.get("source", ""),
                    "journal": article.get("fulljournalname", ""),
                    "publication_date": article.get("pubdate", ""),
                    "doi": article.get("articleids", [{}])[0].get("value", "") if article.get("articleids") else "",
                    "url": f"https://www.ncbi.nlm.nih.gov/pmc/articles/PMC{pmcid}/", "keywords": []
                })
    return papers


async def fetch_biorxiv_papers(query: str, max_results: int = 50, server: str = "biorxiv") -> List[Dict]:
    """Fetch preprints from bioRxiv/medRxiv via Europe PMC API"""
    papers = []
    publisher = "bioRxiv" if server == "biorxiv" else "medRxiv"
    search_query = f"({query}) AND SRC:PPR AND PUBLISHER:{publisher}"
    async with httpx.AsyncClient(timeout=30.0) as http_client:
        resp = await http_client.get(
            "https://www.ebi.ac.uk/europepmc/webservices/rest/search",
            params={"query": search_query, "format": "json", "pageSize": min(max_results, 100), "resultType": "lite"}
        )
        if resp.status_code != 200:
            return papers
        results = resp.json().get("resultList", {}).get("result", [])
        for item in results[:max_results]:
            author_str = item.get("authorString", "")
            authors = [a.strip() for a in author_str.split(",")][:10] if author_str else []
            papers.append({
                "source": server, "external_id": item.get("doi", item.get("id", "")),
                "title": item.get("title", ""), "authors": authors,
                "abstract": item.get("abstractText", ""), "journal": server,
                "publication_date": item.get("firstPublicationDate", ""),
                "doi": item.get("doi", ""),
                "url": f"https://doi.org/{item.get('doi', '')}" if item.get("doi") else "",
                "keywords": []
            })
    return papers


async def fetch_clinicaltrials(query: str, max_results: int = 50) -> List[Dict]:
    """Fetch clinical trials using curl subprocess (httpx gets 403 from TLS fingerprinting)."""
    papers = []
    import urllib.parse
    encoded_query = urllib.parse.quote(query)
    url = f"https://clinicaltrials.gov/api/v2/studies?query.term={encoded_query}&pageSize={max_results}&format=json"
    try:
        proc = await asyncio.create_subprocess_exec(
            "curl", "-s", "--max-time", "30", url,
            stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE
        )
        stdout, stderr = await asyncio.wait_for(proc.communicate(), timeout=35)
        if proc.returncode != 0:
            logger.error(f"ClinicalTrials curl failed: {stderr.decode()[:200]}")
            return papers
        data = json_lib.loads(stdout.decode())
        studies = data.get("studies", [])
        for study in studies:
            protocol = study.get("protocolSection", {})
            id_module = protocol.get("identificationModule", {})
            desc_module = protocol.get("descriptionModule", {})
            status_module = protocol.get("statusModule", {})
            nct_id = id_module.get("nctId", "")
            title = id_module.get("officialTitle") or id_module.get("briefTitle", "")
            conditions = protocol.get("conditionsModule", {}).get("conditions", [])
            sponsors = protocol.get("sponsorCollaboratorsModule", {})
            lead = sponsors.get("leadSponsor", {}).get("name", "") if sponsors else ""
            papers.append({
                "source": "clinicaltrials", "external_id": nct_id, "title": title,
                "authors": [lead] if lead else [],
                "abstract": desc_module.get("briefSummary", ""),
                "journal": "ClinicalTrials.gov",
                "publication_date": status_module.get("studyFirstPostDateStruct", {}).get("date", ""),
                "doi": "", "url": f"https://clinicaltrials.gov/study/{nct_id}",
                "keywords": conditions
            })
    except (asyncio.TimeoutError, json_lib.JSONDecodeError, Exception) as e:
        logger.error(f"ClinicalTrials fetch error: {e}")
    return papers
