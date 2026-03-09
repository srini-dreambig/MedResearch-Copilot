import os
import logging
import json
import asyncio
from typing import Dict, List, Optional
from emergentintegrations.llm.chat import LlmChat, UserMessage
from db import db, get_paper_collection
from services.nlp import extract_entities

logger = logging.getLogger(__name__)

AVAILABLE_MODELS = {
    "openai": ["gpt-5.2", "gpt-4o", "gpt-4o-mini"],
    "anthropic": ["claude-sonnet-4-5-20250929", "claude-haiku-4-5-20251001"],
    "gemini": ["gemini-3-flash-preview", "gemini-3-pro-preview"]
}

# Each agent uses a different model for diverse reasoning perspectives
AGENT_MODEL_MAP = {
    "literature_review": ("openai", "gpt-5.2"),
    "evidence_synthesis": ("anthropic", "claude-sonnet-4-5-20250929"),
    "drug_discovery": ("gemini", "gemini-3-flash-preview"),
    "clinical_insights": ("openai", "gpt-5.2"),
}
ORCHESTRATOR_MODEL = ("anthropic", "claude-sonnet-4-5-20250929")

AGENT_DEFINITIONS = {
    "literature_review": {
        "name": "Literature Review Agent (GPT-5.2)",
        "system": """You are a Literature Review Agent specialized in synthesizing medical research.
Your role: Analyze provided research papers and create comprehensive literature summaries.
Focus on: Study design, sample sizes, key findings, limitations, and conclusions.
Always cite papers using [1], [2] format. Be precise and evidence-based."""
    },
    "evidence_synthesis": {
        "name": "Evidence Synthesis Agent (Claude Sonnet 4.5)",
        "system": """You are an Evidence Synthesis Agent that evaluates strength of evidence.
Your role: Compare findings across multiple studies, identify consensus and contradictions.
Rate evidence strength: Strong (multiple RCTs), Moderate (observational), Weak (case reports).
Highlight areas of agreement and disagreement between studies."""
    },
    "drug_discovery": {
        "name": "Drug Discovery Agent (Gemini 3 Flash)",
        "system": """You are a Drug Discovery Agent specialized in pharmacology and molecular mechanisms.
Your role: Explain drug mechanisms of action, drug-target interactions, and pharmacological pathways.
Connect molecular findings to clinical outcomes. Identify potential drug repurposing opportunities.
Reference specific molecular targets, pathways, and biomarkers."""
    },
    "clinical_insights": {
        "name": "Clinical Insights Agent (GPT-5.2)",
        "system": """You are a Clinical Insights Agent focused on translational medicine.
Your role: Translate research findings into clinical implications.
Discuss: Treatment protocols, patient stratification, biomarker-guided therapy, clinical trial design.
Consider real-world applicability, patient populations, and standard of care."""
    }
}


def _map_model(provider: str, model: str) -> tuple:
    if provider == "anthropic":
        if model == "claude-sonnet-4.5":
            model = "claude-sonnet-4-5-20250929"
        elif model == "claude-haiku-4.5":
            model = "claude-haiku-4-5-20251001"
    elif provider == "gemini":
        if model == "gemini-3-flash":
            model = "gemini-3-flash-preview"
        elif model == "gemini-3-pro":
            model = "gemini-3-pro-preview"
    return provider, model


def _select_agents(query: str) -> List[str]:
    """Select which agents to activate based on query content."""
    query_lower = query.lower()
    agents = ["literature_review"]

    drug_keywords = ["drug", "treatment", "therapy", "mechanism", "inhibitor", "target", "dose", "pharmacol"]
    clinical_keywords = ["clinical", "trial", "patient", "outcome", "protocol", "guideline", "diagnosis"]
    evidence_keywords = ["evidence", "meta-analysis", "systematic review", "compare", "contradiction", "consensus", "versus"]

    if any(kw in query_lower for kw in drug_keywords):
        agents.append("drug_discovery")
    if any(kw in query_lower for kw in clinical_keywords):
        agents.append("clinical_insights")
    if any(kw in query_lower for kw in evidence_keywords):
        agents.append("evidence_synthesis")

    if len(agents) == 1:
        agents.append("evidence_synthesis")

    return agents[:3]


async def _build_context(query: str) -> tuple:
    """Build research context from vector DB and knowledge graph."""
    collection = get_paper_collection()
    context_papers = []
    citations = []

    try:
        search_results = collection.query(query_texts=[query], n_results=5)
    except Exception:
        search_results = {"ids": [[]], "documents": [[]]}

    if search_results.get("ids") and search_results["ids"][0]:
        for paper_id in search_results["ids"][0]:
            paper = await db.papers.find_one({"paper_id": paper_id}, {"_id": 0})
            if paper:
                context_papers.append(paper)
                citations.append({
                    "paper_id": paper["paper_id"], "title": paper["title"],
                    "authors": paper.get("authors", [])[:3], "source": paper["source"],
                    "url": paper.get("url", ""),
                    "evidence_score": paper.get("evidence_score")
                })

    context = ""
    if context_papers:
        context = "Relevant research papers:\n\n"
        for i, paper in enumerate(context_papers, 1):
            score_str = f" [Evidence Score: {paper.get('evidence_score', 'N/A')}]" if paper.get('evidence_score') else ""
            context += f"[{i}] {paper['title']}{score_str}\n"
            context += f"Authors: {', '.join(paper.get('authors', [])[:3])}\n"
            context += f"Abstract: {paper.get('abstract', '')[:500]}...\n\n"

    entities = extract_entities(query)
    graph_context = ""
    for entity_type, entity_list in entities.items():
        for entity_name in entity_list[:2]:
            rels = await db.relationships.find(
                {"$or": [{"source_name": entity_name.lower()}, {"target_name": entity_name.lower()}]},
                {"_id": 0}
            ).to_list(5)
            if rels:
                graph_context += f"\nKnowledge graph for {entity_name}:\n"
                for rel in rels:
                    graph_context += f"- {rel['source_name']} {rel['relationship_type']} {rel['target_name']}\n"

    return context, graph_context, citations, context_papers


async def run_multi_agent_reasoning(query: str, session_id: str, provider: str, model: str) -> Dict:
    """Run multi-agent reasoning system with mixed models over research corpus."""
    api_key = os.environ.get("EMERGENT_LLM_KEY")
    if not api_key:
        raise ValueError("LLM API key not configured")

    provider, model = _map_model(provider, model)
    context, graph_context, citations, context_papers = await _build_context(query)
    selected_agents = _select_agents(query)

    agent_responses = {}

    async def _run_agent(agent_key: str):
        agent_def = AGENT_DEFINITIONS[agent_key]
        agent_provider, agent_model = AGENT_MODEL_MAP.get(agent_key, (provider, model))
        system_msg = agent_def["system"]
        if context:
            system_msg += f"\n\n{context}"
        if graph_context:
            system_msg += f"\n\n{graph_context}"

        chat = LlmChat(api_key=api_key, session_id=f"{agent_key}_{session_id}", system_message=system_msg)
        chat.with_model(agent_provider, agent_model)
        try:
            response = await chat.send_message(UserMessage(text=query))
            return agent_key, {"name": agent_def["name"], "response": response, "model": f"{agent_provider}/{agent_model}"}
        except Exception as e:
            logger.error(f"Agent {agent_key} ({agent_provider}/{agent_model}) error: {e}")
            # Fallback to user's chosen model
            try:
                fallback_chat = LlmChat(api_key=api_key, session_id=f"{agent_key}_fb_{session_id}", system_message=system_msg)
                fallback_chat.with_model(provider, model)
                response = await fallback_chat.send_message(UserMessage(text=query))
                return agent_key, {"name": agent_def["name"], "response": response, "model": f"{provider}/{model} (fallback)"}
            except Exception as e2:
                logger.error(f"Agent {agent_key} fallback error: {e2}")
                return agent_key, {"name": agent_def["name"], "response": f"[Agent error: {str(e)}]", "model": "error"}

    # Run agents concurrently for speed
    tasks = [_run_agent(agent_key) for agent_key in selected_agents]
    results = await asyncio.gather(*tasks)
    for key, resp in results:
        agent_responses[key] = resp

    # Orchestrator: synthesize agent responses using a different model
    orch_provider, orch_model = ORCHESTRATOR_MODEL
    synthesis_prompt = f"""You are the Research Copilot Orchestrator. Multiple specialist agents (using different AI models for diverse perspectives) have analyzed the query.
Synthesize their insights into a single, coherent, well-structured response.

User Query: {query}

Agent Analyses:
"""
    for key, resp in agent_responses.items():
        synthesis_prompt += f"\n--- {resp['name']} ({resp.get('model', 'unknown')}) ---\n{resp['response']}\n"

    synthesis_prompt += "\nProvide a unified response that:\n1. Integrates all agent perspectives\n2. Cites papers using [1], [2] format\n3. Notes evidence strength and any contradictions\n4. Gives clear clinical/research implications"

    orchestrator = LlmChat(
        api_key=api_key, session_id=f"orchestrator_{session_id}",
        system_message="You are a senior medical research synthesizer. Create unified, well-cited responses from multiple specialist analyses. You integrate findings from different AI models to provide the most comprehensive answer."
    )
    orchestrator.with_model(orch_provider, orch_model)

    try:
        final_response = await orchestrator.send_message(UserMessage(text=synthesis_prompt))
    except Exception as e:
        logger.error(f"Orchestrator error: {e}")
        final_response = "\n\n".join([f"**{r['name']}:**\n{r['response']}" for r in agent_responses.values()])

    agents_used = [{"key": k, "name": v["name"], "model": v.get("model", "")} for k, v in agent_responses.items()]
    agents_used.append({"key": "orchestrator", "name": "Research Orchestrator", "model": f"{orch_provider}/{orch_model}"})

    return {
        "response": final_response,
        "citations": citations,
        "agents_used": agents_used,
        "model_used": f"mixed ({', '.join(set(v.get('model','') for v in agent_responses.values()))})"
    }


async def run_simple_chat(query: str, session_id: str, provider: str, model: str) -> Dict:
    """Simple single-model chat for quick queries."""
    api_key = os.environ.get("EMERGENT_LLM_KEY")
    if not api_key:
        raise ValueError("LLM API key not configured")

    provider, model = _map_model(provider, model)
    context, graph_context, citations, _ = await _build_context(query)

    system_message = """You are a Medical Research Copilot, an AI assistant specialized in biomedical research.
When answering: 1) Base answers on provided research context 2) Cite papers using [1], [2] format
3) Be precise and scientific 4) Acknowledge uncertainty 5) Suggest related topics."""
    if context:
        system_message += f"\n\n{context}"
    if graph_context:
        system_message += f"\n\n{graph_context}"

    chat = LlmChat(api_key=api_key, session_id=f"chat_{session_id}", system_message=system_message)
    chat.with_model(provider, model)
    response = await chat.send_message(UserMessage(text=query))

    return {
        "response": response,
        "citations": citations,
        "agents_used": [{"key": "single", "name": "Research Copilot"}],
        "model_used": f"{provider}/{model}"
    }
