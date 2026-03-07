import re
import logging
from typing import Dict, List

logger = logging.getLogger(__name__)

def extract_entities(text: str) -> Dict[str, List[str]]:
    entities = {
        "drugs": [], "diseases": [], "genes": [],
        "biomarkers": [], "outcomes": []
    }
    text_lower = text.lower()

    drug_patterns = [
        r'\b(pembrolizumab|nivolumab|atezolizumab|durvalumab|ipilimumab)\b',
        r'\b(\w+mab|\w+nib|\w+tide|\w+stat|\w+pril)\b',
        r'\b(aspirin|metformin|insulin|dexamethasone|prednisone)\b'
    ]
    disease_patterns = [
        r'\b(cancer|carcinoma|melanoma|leukemia|lymphoma|tumor)\b',
        r'\b(diabetes|hypertension|asthma|covid-19|pneumonia)\b',
        r'\b(alzheimer|parkinson|stroke|infection|inflammation)\b'
    ]
    gene_patterns = [
        r'\b(BRCA1|BRCA2|TP53|KRAS|EGFR|HER2|ALK|ROS1)\b',
        r'\b(PD-L1|PD-1|CTLA-4|CD\d+)\b',
        r'\b([A-Z]{2,}\d*[A-Z]*)\b'
    ]
    biomarker_patterns = [
        r'\b(PSA|CEA|AFP|CA-125|HbA1c)\b',
        r'\b(troponin|creatinine|albumin|hemoglobin)\b'
    ]
    outcome_patterns = [
        r'\b(survival|mortality|response|remission|progression)\b',
        r'\b(efficacy|safety|toxicity|adverse events)\b'
    ]

    for pattern in drug_patterns:
        matches = re.findall(pattern, text_lower, re.IGNORECASE)
        entities["drugs"].extend([m for m in matches if m and len(m) > 2])
    for pattern in disease_patterns:
        matches = re.findall(pattern, text_lower, re.IGNORECASE)
        entities["diseases"].extend(matches)
    for pattern in gene_patterns:
        matches = re.findall(pattern, text, re.IGNORECASE)
        entities["genes"].extend([m for m in matches if m and len(m) > 2 and m.isupper()])
    for pattern in biomarker_patterns:
        matches = re.findall(pattern, text, re.IGNORECASE)
        entities["biomarkers"].extend(matches)
    for pattern in outcome_patterns:
        matches = re.findall(pattern, text_lower, re.IGNORECASE)
        entities["outcomes"].extend(matches)

    for key in entities:
        entities[key] = list(set(entities[key]))[:10]
    return entities


def extract_relationships(entities: Dict[str, List[str]]) -> List[Dict[str, str]]:
    relationships = []
    drugs = entities.get("drugs", [])
    diseases = entities.get("diseases", [])
    genes = entities.get("genes", [])
    biomarkers = entities.get("biomarkers", [])

    for drug in drugs:
        for disease in diseases:
            relationships.append({"source": drug, "source_type": "drug", "relationship": "treats", "target": disease, "target_type": "disease"})
    for gene in genes:
        for disease in diseases:
            relationships.append({"source": gene, "source_type": "gene", "relationship": "associated_with", "target": disease, "target_type": "disease"})
    for biomarker in biomarkers:
        for drug in drugs:
            relationships.append({"source": biomarker, "source_type": "biomarker", "relationship": "predicts_response_to", "target": drug, "target_type": "drug"})
    return relationships[:20]


def compute_evidence_score(paper_data: dict) -> float:
    """Compute evidence quality score (0-1) based on paper metadata."""
    score = 0.0
    if paper_data.get("abstract") and len(paper_data["abstract"]) > 200:
        score += 0.3
    if paper_data.get("authors") and len(paper_data["authors"]) >= 3:
        score += 0.15
    if paper_data.get("doi"):
        score += 0.15
    if paper_data.get("journal") and paper_data["journal"] not in ("biorxiv", "medrxiv"):
        score += 0.1
    if paper_data.get("keywords") and len(paper_data["keywords"]) > 0:
        score += 0.1
    entities = paper_data.get("entities", {})
    entity_count = sum(len(v) for v in entities.values())
    if entity_count >= 3:
        score += 0.2
    return min(score, 1.0)


def detect_contradictions(paper_entities: Dict, all_relationships: list) -> List[Dict]:
    """Detect potential contradictions between papers based on entity relationships."""
    contradictions = []
    treats_pairs = set()
    assoc_pairs = set()

    for rel in all_relationships:
        key = (rel.get("source_name", ""), rel.get("target_name", ""))
        if rel.get("relationship_type") == "treats":
            treats_pairs.add(key)
        elif rel.get("relationship_type") == "associated_with":
            assoc_pairs.add(key)

    drugs = paper_entities.get("drugs", [])
    diseases = paper_entities.get("diseases", [])
    for drug in drugs:
        for disease in diseases:
            key = (drug.lower(), disease.lower())
            rev_key = (disease.lower(), drug.lower())
            if key in assoc_pairs or rev_key in assoc_pairs:
                contradictions.append({
                    "type": "treatment_vs_association",
                    "drug": drug,
                    "disease": disease,
                    "note": f"{drug} treats {disease} but also has general association — may indicate complex relationship"
                })
    return contradictions
