from fastapi import APIRouter, HTTPException
import json
import os
from typing import List, Dict, Any, Optional

from agent.nodes.analyst import run_analyst
from agent.nodes.risk_assessor import run_risk_assessor
from agent.nodes.fit_matcher import run_fit_matcher, load_persona_evidence
from agent.nodes.pricing import run_pricing_strategist
from agent.graphs.bid_graph import MIN_FIT, MAX_RISK

router = APIRouter(prefix="/jobs", tags=["jobs"])

BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
DATA_DIR = os.path.join(BASE_DIR, "data")

_CACHE: Dict[str, List[Dict[str, Any]]] = {}


def load_jobs() -> List[Dict[str, Any]]:
    feed_path = os.path.join(DATA_DIR, "job_stream", "scouting_feed.json")
    if os.path.exists(feed_path):
        with open(feed_path, "r", encoding="utf-8") as f:
            return json.load(f)
    return []


def _evidence_details(evidence: List[Dict[str, Any]], ids: List[str]) -> List[Dict[str, Any]]:
    by_id = {e.get("evidence_id"): e for e in evidence}
    return [
        {
            "evidence_id": e.get("evidence_id"),
            "title": e.get("title"),
            "summary": e.get("summary"),
            "outcome": e.get("outcome"),
            "skills": e.get("skills", []),
            "date": e.get("date"),
            "client_industry": e.get("client_industry"),
        }
        for e in (by_id[i] for i in ids if i in by_id)
    ]


def _analyse_job(job: Dict[str, Any], persona_id: str) -> Dict[str, Any]:
    spec = run_analyst(job)
    risk = run_risk_assessor(job)
    fit = run_fit_matcher(spec.model_dump(), persona_id)

    if job.get("is_duplicate"):
        rec, reason = "skip", "Duplicate posting."
    elif risk.is_scam:
        rec, reason = "skip", f"Risk flags: {', '.join(risk.flags)}"
    elif risk.score > MAX_RISK:
        rec, reason = "skip", f"Risk score {risk.score:.2f} above ceiling."
    elif fit.score < MIN_FIT:
        rec, reason = "skip", f"Low portfolio fit ({int(fit.score * 100)}%)."
    else:
        rec = "bid"
        reason = (
            "Prompt injection quarantined; strong evidence fit for the real brief."
            if risk.has_injection
            else "Strong evidence fit and clean risk profile."
        )

    budget = job.get("budget", {}) or {}
    return {
        "job_id": job.get("feed_id", job.get("job_id", "J-0")),
        "title": job.get("title", ""),
        "description": job.get("description", ""),
        "category": job.get("category", "General"),
        "required_skills": job.get("required_skills", []),
        "budget_display": f"${budget.get('min', 0):,} - ${budget.get('max', 0):,}",
        "budget": budget,
        "connects_cost": job.get("connects_cost", 8),
        "fit_score": fit.score,
        "risk_score": risk.score,
        "risk_flags": risk.flags,
        "recommendation": rec,
        "reason": reason,
        "is_scam": risk.is_scam,
        "has_injection": risk.has_injection,
        "evidence_ids": fit.evidence_ids,
        "matched_skills": fit.matched_skills,
        "missing_skills": fit.missing_skills,
        "client_history": job.get("client_history", {}),
    }


def _ranked_jobs(persona_id: str) -> List[Dict[str, Any]]:
    if persona_id in _CACHE:
        return _CACHE[persona_id]
    ranked = [_analyse_job(job, persona_id) for job in load_jobs()]
    ranked.sort(key=lambda item: (
        0 if item["recommendation"] == "bid" else 1,
        -item["fit_score"],
        item["risk_score"],
    ))
    _CACHE[persona_id] = ranked
    return ranked


@router.get("")
def list_jobs(filter_action: Optional[str] = None, persona_id: str = "persona-ai-ml", limit: int = 40):
    ranked = _ranked_jobs(persona_id)
    results = [job for job in ranked if not filter_action or filter_action == job["recommendation"]]
    return results[:limit]


@router.get("/{job_id}")
def get_job_detail(job_id: str):
    for job in load_jobs():
        if job.get("feed_id") == job_id or job.get("job_id") == job_id:
            return job
    raise HTTPException(status_code=404, detail="Job not found")


@router.get("/{job_id}/analysis")
def get_job_analysis(job_id: str, persona_id: str = "persona-ai-ml"):
    target = None
    for job in load_jobs():
        if job.get("feed_id") == job_id or job.get("job_id") == job_id:
            target = job
            break
    if not target:
        raise HTTPException(status_code=404, detail="Job not found")

    spec = run_analyst(target)
    risk = run_risk_assessor(target)
    fit = run_fit_matcher(spec.model_dump(), persona_id)
    quote = run_pricing_strategist(spec, target, persona_id)
    evidence = load_persona_evidence(persona_id)

    summary = _analyse_job(target, persona_id)
    return {
        "job": target,
        "job_id": job_id,
        "persona_id": persona_id,
        "job_spec": spec.model_dump(),
        "risk_report": risk.model_dump(),
        "fit_report": fit.model_dump(),
        "price_quote": quote.model_dump(),
        "recommendation": summary["recommendation"],
        "reason": summary["reason"],
        "evidence_details": _evidence_details(evidence, fit.evidence_ids),
        "thresholds": {"min_fit_score_to_bid": MIN_FIT, "max_risk_score_to_bid": MAX_RISK},
    }