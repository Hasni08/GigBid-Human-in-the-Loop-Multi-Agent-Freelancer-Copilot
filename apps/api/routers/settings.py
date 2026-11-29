from fastapi import APIRouter
import os
from agent.memory.store import MemoryStore
from apps.api.schemas.models import StyleRuleCreate

router = APIRouter(prefix="/settings", tags=["settings"])

BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
memory = MemoryStore(os.path.join(BASE_DIR, "data", "processed", "memory"))

@router.get("/memory")
def get_memory_items():
    return {
        "style_rules": memory.get_style_rules(),
        "outcome_patterns": memory.get_outcome_patterns()
    }

@router.delete("/memory/style/{rule_id}")
def delete_style_rule(rule_id: str):
    success = memory.delete_style_rule(rule_id)
    return {"status": "deleted" if success else "not_found", "rule_id": rule_id}

@router.post("/memory/style")
def add_style_rule(req: StyleRuleCreate):
    rule = {
        "rule_id": memory._next_rule_id(),
        "instruction": req.instruction,
        "source": "manual_user_entry"
    }
    memory.style_memory.append(rule)
    memory._save_style()
    return {"status": "created", "rule": rule}
