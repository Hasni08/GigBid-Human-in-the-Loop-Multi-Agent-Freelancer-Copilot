import json
import os
import re
from typing import Dict, Any, List
from agent.handoffs import FitReport
from rag.retriever import retrieve_evidence

PERSONA_KEYS = {
    "persona-ai-ml": "ai_ml_engineer",
    "ai_ml": "ai_ml_engineer",
    "persona-fullstack": "full_stack_developer",
    "persona-data-analyst": "data_analyst",
}

PERSONA_DOMAINS = {
    "persona-ai-ml": "AI & Machine Learning",
    "persona-fullstack": "Full-Stack Web Development",
    "persona-data-analyst": "Data Analytics & BI",
}


def persona_key(persona_id: str) -> str:
    pid = (persona_id or "").lower()
    if "ai" in pid:
        return "ai_ml_engineer"
    if "full" in pid:
        return "full_stack_developer"
    return "data_analyst"


def load_persona_evidence(persona_id: str) -> List[Dict[str, Any]]:
    base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    cs_dir = os.path.join(base_dir, "data", "personas", persona_key(persona_id), "case_studies")
    evidence = []
    if os.path.exists(cs_dir):
        for f in sorted(os.listdir(cs_dir)):
            if f.endswith(".json"):
                with open(os.path.join(cs_dir, f), "r", encoding="utf-8") as file:
                    evidence.append(json.load(file))
    return evidence


def _norm(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", (text or "").lower()).strip()


def _skill_match(requirement: str, evidence_skills: List[str]) -> float:
    """Returns 1.0 for a direct match, 0.5 for a partial token match, else 0.0."""
    req = _norm(requirement)
    if not req:
        return 0.0
    req_tokens = {t for t in req.split() if len(t) > 2}
    best = 0.0
    for skill in evidence_skills:
        sk = _norm(skill)
        if not sk:
            continue
        if req == sk or req in sk or sk in req:
            return 1.0
        sk_tokens = {t for t in sk.split() if len(t) > 2}
        if req_tokens and sk_tokens:
            overlap = len(req_tokens & sk_tokens) / len(req_tokens | sk_tokens)
            best = max(best, overlap * 0.5)
    return best


def run_fit_matcher(job_spec: Dict[str, Any], persona_id: str) -> FitReport:
    """Maps every requirement to portfolio evidence and returns a grounded fit score."""
    corpus = load_persona_evidence(persona_id)
    skills = job_spec.get("required_skills", []) or []
    category = job_spec.get("category", "General")
    query = f"{job_spec.get('title', '')} {' '.join(skills)} {' '.join(job_spec.get('deliverables', [])[:2])}"

    retrieved = retrieve_evidence(query, corpus, k=6)

    requirement_matrix: List[Dict[str, Any]] = []
    matched_skills: List[str] = []
    missing_skills: List[str] = []
    proof_counts: Dict[str, int] = {}

    for req in skills:
        scored = []
        for item in corpus:
            score = _skill_match(req, item.get("skills", []))
            if score > 0:
                scored.append((score, item))
        scored.sort(key=lambda pair: pair[0], reverse=True)
        proofs = [item.get("evidence_id") for _, item in scored[:3]]
        if proofs:
            matched_skills.append(req)
            for pid in proofs:
                proof_counts[pid] = proof_counts.get(pid, 0) + 1
        else:
            missing_skills.append(req)
        requirement_matrix.append({
            "requirement": req,
            "matched": bool(proofs),
            "evidence_ids": proofs,
            "best_evidence_title": scored[0][1].get("title") if scored else None,
        })

    # Order evidence by how many requirements it proves, then by retrieval rank.
    retrieved_ids = [item.get("evidence_id") for item in retrieved]
    ordered = sorted(proof_counts, key=lambda pid: proof_counts[pid], reverse=True)
    evidence_ids: List[str] = []
    for pid in ordered + retrieved_ids:
        if pid and pid not in evidence_ids:
            evidence_ids.append(pid)
    evidence_ids = evidence_ids[:8]

    match_fraction = len(matched_skills) / max(1, len(skills)) if skills else 0.0
    coverage = min(1.0, len(evidence_ids) / 5.0)
    domain_bonus = 0.10 if PERSONA_DOMAINS.get(persona_id) == category else 0.0
    score = 0.65 * match_fraction + 0.25 * coverage + domain_bonus
    if not skills:
        score = 0.45 * coverage + domain_bonus
    score = round(min(1.0, max(0.0, score)), 2)

    return FitReport(
        score=score,
        matched_skills=matched_skills,
        missing_skills=missing_skills,
        evidence_ids=evidence_ids,
        requirement_matrix=requirement_matrix,
        reasoning=(
            f"Matched {len(matched_skills)}/{len(skills)} required skills to "
            f"{len(evidence_ids)} portfolio items. Category: {category}; "
            f"persona domain match: {bool(domain_bonus)}."
        ),
    )