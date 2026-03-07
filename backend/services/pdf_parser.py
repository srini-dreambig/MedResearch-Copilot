import httpx
import logging
import re
from typing import Dict

logger = logging.getLogger(__name__)


async def parse_pdf_from_url(pdf_url: str) -> Dict:
    """Parse PDF from URL - extract text using basic HTTP-based extraction.
    Falls back to metadata extraction for unsupported sources."""
    parsed = {
        "title": "", "authors": [], "abstract": "",
        "sections": [], "references": [], "full_text": ""
    }

    # Try to fetch and extract from Europe PMC full text API if DOI available
    doi_match = re.search(r'10\.\d+/[\w\.\-/]+', pdf_url)
    if doi_match:
        doi = doi_match.group()
        parsed["doi"] = doi
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                # Try Europe PMC full text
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

                        # Try to get full text from PMC
                        pmcid = item.get("pmcid", "")
                        if pmcid:
                            ft_resp = await client.get(
                                f"https://www.ebi.ac.uk/europepmc/webservices/rest/{pmcid}/fullTextXML"
                            )
                            if ft_resp.status_code == 200:
                                text = ft_resp.text
                                # Extract sections from XML
                                sections = re.findall(r'<sec[^>]*>.*?<title>(.*?)</title>(.*?)</sec>', text, re.DOTALL)
                                for sec_title, sec_body in sections[:20]:
                                    clean_body = re.sub(r'<[^>]+>', ' ', sec_body).strip()
                                    if clean_body:
                                        parsed["sections"].append({"title": sec_title, "text": clean_body[:2000]})

                                refs = re.findall(r'<ref[^>]*>.*?<article-title>(.*?)</article-title>', text, re.DOTALL)
                                parsed["references"] = [re.sub(r'<[^>]+>', '', r).strip() for r in refs[:50]]

                                all_text = re.sub(r'<[^>]+>', ' ', text)
                                parsed["full_text"] = ' '.join(all_text.split())[:50000]
        except Exception as e:
            logger.error(f"PDF metadata extraction error: {e}")

    return parsed
