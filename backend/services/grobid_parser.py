import httpx
import asyncio
import re
import logging
from typing import Dict, List, Optional
from xml.etree import ElementTree as ET

logger = logging.getLogger(__name__)

GROBID_URL = "https://kermitt2-grobid.hf.space/api"
TEI_NS = {"tei": "http://www.tei-c.org/ns/1.0"}


def _text(el) -> str:
    """Extract all text from an element, stripping tags."""
    return "".join(el.itertext()).strip() if el is not None else ""


def _parse_tei_xml(xml_text: str) -> Dict:
    """Parse GROBID TEI XML output into structured data."""
    result = {
        "title": "", "authors": [], "abstract": "", "journal": "",
        "doi": "", "date": "", "sections": [], "references": [],
        "full_text": "", "keywords": []
    }
    try:
        root = ET.fromstring(xml_text)
    except ET.ParseError as e:
        logger.error(f"TEI XML parse error: {e}")
        return result

    # Title
    title_el = root.find(".//tei:teiHeader//tei:titleStmt/tei:title[@type='main']", TEI_NS)
    result["title"] = _text(title_el)

    # Authors
    for author_el in root.findall(".//tei:teiHeader//tei:author", TEI_NS):
        forename = _text(author_el.find("tei:persName/tei:forename", TEI_NS))
        surname = _text(author_el.find("tei:persName/tei:surname", TEI_NS))
        name = f"{forename} {surname}".strip()
        if name:
            result["authors"].append(name)

    # Abstract
    abstract_el = root.find(".//tei:teiHeader//tei:profileDesc/tei:abstract", TEI_NS)
    if abstract_el is not None:
        result["abstract"] = _text(abstract_el)

    # Journal
    journal_el = root.find(".//tei:teiHeader//tei:monogr/tei:title[@level='j']", TEI_NS)
    result["journal"] = _text(journal_el)

    # DOI
    for idno in root.findall(".//tei:teiHeader//tei:idno", TEI_NS):
        if idno.get("type") == "DOI":
            result["doi"] = _text(idno)
            break

    # Date
    date_el = root.find(".//tei:teiHeader//tei:date[@type='published']", TEI_NS)
    if date_el is not None:
        result["date"] = date_el.get("when", _text(date_el))

    # Body sections
    body = root.find(".//tei:text/tei:body", TEI_NS)
    full_parts = []
    if body is not None:
        for div in body.findall("tei:div", TEI_NS):
            head = div.find("tei:head", TEI_NS)
            section_title = _text(head) if head is not None else ""
            paragraphs = []
            for p in div.findall("tei:p", TEI_NS):
                txt = _text(p)
                if txt:
                    paragraphs.append(txt)
            section_text = "\n".join(paragraphs)
            if section_text:
                result["sections"].append({"title": section_title, "text": section_text[:3000]})
                full_parts.append(f"## {section_title}\n{section_text}" if section_title else section_text)
    result["full_text"] = "\n\n".join(full_parts)[:100000]

    # References
    for bib in root.findall(".//tei:text//tei:listBibl/tei:biblStruct", TEI_NS):
        ref_title_el = bib.find(".//tei:title[@level='a']", TEI_NS)
        ref_title = _text(ref_title_el)
        if ref_title:
            result["references"].append(ref_title)

    # Keywords
    for kw_el in root.findall(".//tei:teiHeader//tei:keywords/tei:term", TEI_NS):
        kw = _text(kw_el)
        if kw:
            result["keywords"].append(kw)

    return result


async def parse_pdf_with_grobid(pdf_url: str) -> Optional[Dict]:
    """Download a PDF and parse it using GROBID service."""
    try:
        # Download PDF
        async with httpx.AsyncClient(timeout=30.0, follow_redirects=True) as client:
            pdf_resp = await client.get(pdf_url)
            if pdf_resp.status_code != 200 or len(pdf_resp.content) < 1000:
                logger.warning(f"PDF download failed or too small: {pdf_url}")
                return None

        # Send to GROBID
        proc = await asyncio.create_subprocess_exec(
            "curl", "-s", "--max-time", "60",
            "-X", "POST", f"{GROBID_URL}/processFulltextDocument",
            "-F", "input=@-",
            "-F", "consolidateHeader=1",
            stdin=asyncio.subprocess.PIPE,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE
        )
        stdout, stderr = await asyncio.wait_for(
            proc.communicate(input=pdf_resp.content), timeout=90
        )
        if proc.returncode != 0:
            logger.error(f"GROBID curl error: {stderr.decode()[:200]}")
            return None

        xml_text = stdout.decode("utf-8", errors="replace")
        if not xml_text.strip().startswith("<?xml"):
            logger.error(f"GROBID returned non-XML: {xml_text[:200]}")
            return None

        return _parse_tei_xml(xml_text)

    except (asyncio.TimeoutError, Exception) as e:
        logger.error(f"GROBID parse error for {pdf_url}: {e}")
        return None


async def parse_pdf_header_with_grobid(pdf_content: bytes) -> Optional[Dict]:
    """Parse just the header/metadata from PDF bytes (faster than full text)."""
    try:
        proc = await asyncio.create_subprocess_exec(
            "curl", "-s", "--max-time", "30",
            "-X", "POST", f"{GROBID_URL}/processHeaderDocument",
            "-F", "input=@-",
            "-F", "consolidateHeader=1",
            stdin=asyncio.subprocess.PIPE,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE
        )
        stdout, stderr = await asyncio.wait_for(
            proc.communicate(input=pdf_content), timeout=45
        )
        if proc.returncode != 0:
            return None

        xml_text = stdout.decode("utf-8", errors="replace")
        if not xml_text.strip().startswith("<?xml"):
            return None
        return _parse_tei_xml(xml_text)
    except Exception as e:
        logger.error(f"GROBID header parse error: {e}")
        return None
