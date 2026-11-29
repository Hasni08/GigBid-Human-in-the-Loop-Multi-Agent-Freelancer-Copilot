from fastapi import APIRouter
import json
import os
import time
from typing import Dict, Any, List

from agent.graphs.bid_graph import bid_graph
from apps.api.schemas.models import ProposalSubmissionRequest
from apps.api import store

router = APIRouter(prefix="/proposals", tags=["proposals"])

BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
DATA_DIR = os.path.join(BASE_DIR, "data")
PIPELINE_STORE = store.PIPELINE_STORE


def _load_feed() -> List[Dict[str, Any]]:
    path = os.path.join(DATA_DIR, "job_stream", "scouting_feed.json")
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    return []


def _find_job(job_id: str) -> Dict[str, Any]:
    for job in _load_feed():
        if job.get("feed_id") == job_id or job.get("job_id") == job_id:
            return job
    return {
        "feed_id": job_id,
        "title": "Production Engineering Engagement",
        "description": "Implement verified scalable architecture with comprehensive unit and integration tests.",
        "category": "AI & Machine Learning",
        "required_skills": ["Python", "FastAPI", "Docker"],
        "budget": {"min": 1000, "max": 3000, "currency": "USD"},
        "connects_cost": 8,
        "client_history": {"client_id": "CL-DEMO", "total_spent": 25000, "payment_verified": True},
    }


@router.post("/draft")
def generate_proposal_draft(req: ProposalSubmissionRequest):
    target_job = _find_job(req.job_id)
    started = time.perf_counter()
    out = bid_graph.start(target_job, req.persona_id)
    latency_ms = int((time.perf_counter() - started) * 1000)
    state = out["state"]

    if not out["interrupted"]:
        store.add_run(state, target_job.get("title", ""), req.persona_id, latency_ms)
        return {
            "approval_id": None,
            "thread_id": out["thread_id"],
            "job_id": req.job_id,
            "job_title": target_job.get("title"),
            "persona_id": req.persona_id,
            "status": state.get("status"),
            "skip_reason": state.get("skip_reason"),
            "risk_report": state.get("risk_report"),
            "fit_report": state.get("fit_report"),
            "bid_decision": state.get("bid_decision"),
            "node_history": state.get("node_history", []),
        }

    payload = out["approval"]
    payload["job_title"] = target_job.get("title")
    store.put_pending(payload)
    store.add_run({**payload, "status": "awaiting_approval"}, target_job.get("title", ""), req.persona_id, latency_ms)
    quote = payload.get("price_quote") or {}
    store.upsert_pipeline(
        req.job_id,
        target_job.get("title", ""),
        "drafted",
        float(quote.get("recommended_bid") or 0),
        int((payload.get("dry_run_preview") or {}).get("connects_cost") or 0),
    )
    return payload


@router.get("/pipeline")
def get_pipeline():
    return store.PIPELINE_STORE