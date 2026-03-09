import httpx
import logging
import re
from typing import Dict
from services.grobid_parser import parse_pdf_with_grobid

logger = logging.getLogger(__name__)


async def parse_pdf_from_url(pdf_url: str) -> Dict:
    """Parse PDF — tries GROBID first, falls back to Europe PMC metadata extraction."""
    parsed = {
        "title": "", "authors": [], "abstract": "",
        "sections": [], "references": [], "full_text": "",
        "parser_used": "none"
    }

    # Extract DOI if present
    doi_match = re.search(r'10\.\d+/[\w\.\-/]+', pdf_url)
    doi = doi_match.group() if doi_match else None
    if doi:
        parsed["doi"] = doi

    # Build list of PDF URLs to try with GROBID
    pdf_urls_to_try = []
    if pdf_url.lower().endswith(".pdf"):
        pdf_urls_to_try.append(pdf_url)

    # Try to resolve a PDF URL from DOI via Europe PMC
    pmcid = None
    if doi:
        try:
            async with httpx.AsyncClient(timeout=15.0) as client:
                resp = await client.get(
                    "https://www.ebi.ac.uk/europepmc/webservices/rest/search",
                    params={"query": f'DOI:"{doi}"', "format": "json", "resultType": "core", "pageSize": 1}
                )
                if resp.status_code == 200:
                    results = resp.json().get("resultList", {}).get("result", [])
                    if results:
                        pmcid = results[0].get("pmcid", "")
                        if pmcid:
                            pdf_urls_to_try.append(
                                f"https://europepmc.org/backend/ptpmcrender.fcgi?accid={pmcid}&blobtype=pdf"
                            )
        except Exception:
            pass

    # Strategy 1: Try GROBID with available PDF URLs
    for try_url in pdf_urls_to_try:
        grobid_result = await parse_pdf_with_grobid(try_url)
        if grobid_result and (grobid_result.get("title") or grobid_result.get("full_text")):
            parsed.update(grobid_result)
            parsed["parser_used"] = "grobid"
            return parsed

    # Strategy 2: Fall back to Europe PMC metadata + full text API
    if doi:
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                resp = await client.get(
                    "https://www.ebi.ac.uk/europepmc/webservices/rest/search",
                    params={"query": f'DOI:"{doi}"', "format": "json", "resultType": "core", "pageSize": 1}
                )
                if resp.status_code == 200:
                    results = resp.json().get("resultList", {}).get("result", [])
                    if results:
                        item = results[0]
                        parsed["title"] = item.get("title", "")
                        parsed["abstract"] = item.get("abstractText", "")
                        author_str = item.get("authorString", "")
                        parsed["authors"] = [a.strip() for a in author_str.split(",")][:15] if author_str else []
                        parsed["parser_used"] = "europepmc"

                        pmcid = item.get("pmcid", "")
                        if pmcid:
                            ft_resp = await client.get(
                                f"https://www.ebi.ac.uk/europepmc/webservices/rest/{pmcid}/fullTextXML"
                            )
                            if ft_resp.status_code == 200:
                                text = ft_resp.text
                                sections = re.findall(r'<sec[^>]*>.*?<title>(.*?)</title>(.*?)</sec>', text, re.DOTALL)
                                for sec_title, sec_body in sections[:20]:
                                    clean_body = re.sub(r'<[^>]+>', ' ', sec_body).strip()
                                    if clean_body:
                                        parsed["sections"].append({"title": sec_title, "text": clean_body[:2000]})
                                refs = re.findall(r'<ref[^>]*>.*?<article-title>(.*?)</article-title>', text, re.DOTALL)
                                parsed["references"] = [re.sub(r'<[^>]+>', '', r).strip() for r in refs[:50]]
                                all_text = re.sub(r'<[^>]+>', ' ', text)
                                parsed["full_text"] = ' '.join(all_text.split())[:50000]
                                parsed["parser_used"] = "europepmc_fulltext"
        except Exception as e:
            logger.error(f"Europe PMC extraction error: {e}")

    return parsed
