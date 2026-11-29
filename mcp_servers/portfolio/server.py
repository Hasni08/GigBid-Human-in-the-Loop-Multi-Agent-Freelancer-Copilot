"""
Portfolio MCP Server (read-only).

Served over the Model Context Protocol (stdio). The plain functions below are
also imported directly by the FastAPI backend, so both the API and any MCP
client see the same portfolio data.

Tools: search_evidence, get_case_study, list_skills.
"""

import os
import json
from typing import List, Dict, Any, Optional

from mcp.server.mcpserver import MCPServer
from mcp.types import ToolAnnotations

BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

server = MCPServer(
    "gigbid-portfolio",
    instructions="Read-only access to the freelancer's verified portfolio evidence.",
)


@server.tool(
    name="list_skills",
    description="Returns the verified technical skills for the specified persona.",
    annotations=ToolAnnotations(readOnlyHint=True, openWorldHint=False),
)
def list_skills(persona_id: str = "persona-ai-ml") -> List[str]:
    """Returns the verified technical skills for the specified persona."""
    skills_map = {
        "persona-ai-ml": ["Python", "PyTorch", "LangGraph", "LangChain", "Qdrant", "vLLM", "Docker", "FastAPI"],
        "persona-fullstack": ["Next.js", "React", "TypeScript", "FastAPI", "PostgreSQL", "Tailwind CSS", "Redis"],
        "persona-data-analyst": ["SQL", "dbt Core", "Tableau", "Power BI", "Snowflake", "BigQuery", "Python", "A/B Testing"],
    }
    return skills_map.get(persona_id, skills_map["persona-ai-ml"])


@server.tool(
    name="get_case_study",
    description="Loads a full case study by its unique evidence ID.",
    annotations=ToolAnnotations(readOnlyHint=True, openWorldHint=False),
)
def get_case_study(evidence_id: str) -> Optional[Dict[str, Any]]:
    """Loads a full case study by its unique evidence ID."""
    personas_dir = os.path.join(BASE_DIR, "data", "personas")
    for p in os.listdir(personas_dir):
        cs_file = os.path.join(personas_dir, p, "case_studies", f"{evidence_id}.json")
        if os.path.exists(cs_file):
            with open(cs_file, "r", encoding="utf-8") as f:
                return json.load(f)
    return None


@server.tool(
    name="search_evidence",
    description="Searches portfolio evidence items matching requirement tokens.",
    annotations=ToolAnnotations(readOnlyHint=True, openWorldHint=False),
)
def search_evidence(requirement: str, k: int = 5, persona_id: str = "persona-ai-ml") -> List[Dict[str, Any]]:
    """Searches portfolio evidence items matching requirement tokens."""
    personas_dir = os.path.join(BASE_DIR, "data", "personas")
    p_key = "ai_ml_engineer" if "ai" in persona_id else ("full_stack_developer" if "full" in persona_id else "data_analyst")
    cs_dir = os.path.join(personas_dir, p_key, "case_studies")

    results = []
    if os.path.exists(cs_dir):
        req_words = set(requirement.lower().split())
        for f in os.listdir(cs_dir):
            if f.endswith(".json"):
                with open(os.path.join(cs_dir, f), "r", encoding="utf-8") as file:
                    data = json.load(file)
                    text = f"{data.get('title','')} {data.get('summary','')} {' '.join(data.get('skills',[]))}".lower()
                    overlap = sum(1 for w in req_words if w in text and len(w) > 3)
                    results.append((overlap, data))
        results.sort(key=lambda x: x[0], reverse=True)
    return [item for _, item in results[:k]]


if __name__ == "__main__":
    server.run()