import json
import os
from fastapi import APIRouter, HTTPException
from typing import Dict, Any, List

from mcp_servers.portfolio.server import search_evidence, list_skills

router = APIRouter(prefix="/portfolio", tags=["portfolio"])

BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
PERSONAS_DIR = os.path.join(BASE_DIR, "data", "personas")


@router.get("/evidence/{evidence_id}")
def get_evidence(evidence_id: str):
    for persona in os.listdir(PERSONAS_DIR):
        path = os.path.join(PERSONAS_DIR, persona, "case_studies", f"{evidence_id}.json")
        if os.path.exists(path):
            with open(path, "r", encoding="utf-8") as f:
                item = json.load(f)
            item["persona"] = persona
            return item
    raise HTTPException(status_code=404, detail="Evidence item not found")


@router.get("/search")
def search(q: str, persona_id: str = "persona-ai-ml", k: int = 5) -> List[Dict[str, Any]]:
    return search_evidence(q, k=k, persona_id=persona_id)


@router.get("/skills")
def skills(persona_id: str = "persona-ai-ml") -> List[str]:
    return list_skills(persona_id)