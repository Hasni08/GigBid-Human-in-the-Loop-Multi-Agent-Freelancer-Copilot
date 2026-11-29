"""File-backed demo state so pending approvals, pipeline cards and runs survive an API restart."""
import json
import os
from typing import Any, Dict, List, Optional

BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
STATE_DIR = os.path.join(BASE_DIR, "data", "processed", "ui_state")
os.makedirs(STATE_DIR, exist_ok=True)

PENDING_FILE = os.path.join(STATE_DIR, "pending_approvals.json")
PIPELINE_FILE = os.path.join(STATE_DIR, "pipeline.json")
RUNS_FILE = os.path.join(STATE_DIR, "runs.json")


def _load(path: str, default: Any) -> Any:
    if os.path.exists(path):
        try:
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
        except (json.JSONDecodeError, OSError):
            return default
    return default


def _save(path: str, data: Any) -> None:
    tmp = f"{path}.tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
    os.replace(tmp, path)


PENDING_APPROVALS: Dict[str, Dict[str, Any]] = _load(PENDING_FILE, {})

PIPELINE_STORE: List[Dict[str, Any]] = _load(PIPELINE_FILE, [
    {
        "pipeline_id": "PIPE-001",
        "job_id": "FEED-NORM-002",
        "title": "Senior AI & Machine Learning Engineer (RAG systems)",
        "stage": "interview",
        "client_name": "FinTech Dynamics",
        "bid_amount": 4200.0,
        "connects_spent": 8,
        "updated_at": "Today, 10:45 AM",
    },
    {
        "pipeline_id": "PIPE-002",
        "job_id": "FEED-NORM-006",
        "title": "Full-Stack Dashboard with Next.js & Stripe",
        "stage": "replied",
        "client_name": "SaaS Ventures",
        "bid_amount": 2800.0,
        "connects_spent": 10,
        "updated_at": "Yesterday",
    },
    {
        "pipeline_id": "PIPE-003",
        "job_id": "FEED-NORM-010",
        "title": "dbt Core Semantic Layer Data Modeling",
        "stage": "hired",
        "client_name": "E-Commerce Collective",
        "bid_amount": 3500.0,
        "connects_spent": 8,
        "updated_at": "2 days ago",
    },
    {
        "pipeline_id": "PIPE-004",
        "job_id": "FEED-NORM-004",
        "title": "A/B Testing Analytics Dashboard",
        "stage": "submitted",
        "client_name": "Growth Labs",
        "bid_amount": 3100.0,
        "connects_spent": 10,
        "updated_at": "3 days ago",
    },
    {
        "pipeline_id": "PIPE-005",
        "job_id": "FEED-NORM-021",
        "title": "Pandas Data Pipeline Modernisation",
        "stage": "viewed",
        "client_name": "Retail Insights",
        "bid_amount": 2400.0,
        "connects_spent": 8,
        "updated_at": "4 days ago",
    },
    {
        "pipeline_id": "PIPE-006",
        "job_id": "FEED-NORM-028",
        "title": "TypeScript Platform Migration",
        "stage": "lost",
        "client_name": "Legacy Systems Co",
        "bid_amount": 2000.0,
        "connects_spent": 8,
        "updated_at": "5 days ago",
    },
])

RUN_TRACES: List[Dict[str, Any]] = _load(RUNS_FILE, [])


def save_pending() -> None:
    _save(PENDING_FILE, PENDING_APPROVALS)


def save_pipeline() -> None:
    _save(PIPELINE_FILE, PIPELINE_STORE)


def save_runs() -> None:
    _save(RUNS_FILE, RUN_TRACES)


def get_pending(approval_id: str) -> Optional[Dict[str, Any]]:
    return PENDING_APPROVALS.get(approval_id)


def put_pending(payload: Dict[str, Any]) -> None:
    PENDING_APPROVALS[payload["approval_id"]] = payload
    save_pending()


def pop_pending(approval_id: str) -> Optional[Dict[str, Any]]:
    item = PENDING_APPROVALS.pop(approval_id, None)
    save_pending()
    return item


def upsert_pipeline(job_id: str, title: str, stage: str, bid_amount: float,
                    connects_spent: int, client_name: str = "Verified Marketplace Client") -> Dict[str, Any]:
    for card in PIPELINE_STORE:
        if card.get("job_id") == job_id:
            card.update({
                "stage": stage,
                "bid_amount": bid_amount or card.get("bid_amount", 0),
                "connects_spent": connects_spent,
                "updated_at": "Just now",
            })
            save_pipeline()
            return card
    card = {
        "pipeline_id": f"PIPE-{len(PIPELINE_STORE) + 1:03d}",
        "job_id": job_id,
        "title": title,
        "stage": stage,
        "client_name": client_name,
        "bid_amount": bid_amount,
        "connects_spent": connects_spent,
        "updated_at": "Just now",
    }
    PIPELINE_STORE.insert(0, card)
    save_pipeline()
    return card


def add_run(state: Dict[str, Any], job_title: str, persona: str,
            latency_ms: int = 0) -> Dict[str, Any]:
    run = {
        "run_id": f"RUN-{len(RUN_TRACES) + 1:04d}",
        "job_id": state.get("job_id"),
        "job_title": job_title,
        "persona": persona,
        "decision": (state.get("bid_decision") or {}).get("decision", "skip"),
        "status": state.get("status", "in_progress"),
        "nodes": state.get("node_history", []),
        "traces": state.get("execution_traces", []),
        "total_latency_ms": int(latency_ms),
        "tokens_used": 0,
        "cost_usd": 0.0,
        "execution": "local_deterministic",
        "skip_reason": state.get("skip_reason"),
        "submission": state.get("submission_result"),
    }
    RUN_TRACES.insert(0, run)
    save_runs()
    return run