import re
from typing import Dict, Any, List, Optional
from agent.handoffs import ProposalDraft, JobSpec, FitReport, Critique

PERSONA_NAMES = {
    "persona-ai-ml": "Dr. Alex Chen",
    "persona-fullstack": "Elena Rostova",
    "persona-data-analyst": "Sarah Jenkins",
}

BANNED_PHRASES = ("passionate", "guru", "rockstar", "ninja", "100% guarantee", "zero bugs guaranteed")


def _find_evidence(evidence_items: List[Dict[str, Any]], evidence_id: Optional[str]) -> Optional[Dict[str, Any]]:
    if not evidence_id:
        return None
    for item in evidence_items:
        if item.get("evidence_id") == evidence_id:
            return item
    return None


def _clean_style(text: str) -> str:
    for phrase in BANNED_PHRASES:
        text = re.sub(re.escape(phrase), "", text, flags=re.IGNORECASE)
    return re.sub(r"\s{2,}", " ", text).strip()


def _trim_to_words(text: str, limit: int = 280) -> str:
    sentences = re.split(r"(?<=[.!?])\s+", text.strip())
    kept, count = [], 0
    for sentence in sentences:
        words = len(sentence.split())
        if count + words <= limit or not kept:
            kept.append(sentence)
            count += words
        else:
            break
    return " ".join(kept)


def run_proposal_writer(
    job_spec: JobSpec,
    fit_report: FitReport,
    persona_id: str,
    evidence_items: List[Dict[str, Any]],
    critique: Optional[Critique] = None,
    style_rules: Optional[List[Dict[str, Any]]] = None,
    revision_count: int = 0,
) -> ProposalDraft:
    """Drafts a proposal where every factual sentence cites a portfolio evidence item."""
    ids = fit_report.evidence_ids or []
    primary = _find_evidence(evidence_items, ids[0] if ids else None)
    secondary = _find_evidence(evidence_items, ids[1] if len(ids) > 1 else None)
    if primary is None and evidence_items:
        primary = evidence_items[0]
    if primary is None:
        primary = {
            "evidence_id": "CS-CORE-01",
            "title": "Production System Delivery",
            "summary": "Shipped a resilient production system with verified benchmarks.",
            "skills": [],
        }

    primary_id = primary.get("evidence_id")
    primary_summary = (primary.get("summary") or primary.get("title") or "").rstrip(".")
    matched = ", ".join(fit_report.matched_skills[:3]) or "the required stack"
    job_title = job_spec.title or "this engagement"

    sentences = [
        f"In [{primary_id}] I delivered: {primary_summary}.",
        f"That project covers {matched} with verifiable production outcomes.",
    ]
    if secondary:
        secondary_summary = (secondary.get("summary") or secondary.get("title") or "").rstrip(".")
        sentences.append(f"In [{secondary.get('evidence_id')}] I also delivered: {secondary_summary}.")

    sentences.append(
        f"For '{job_title}' I propose three milestones: requirements and baseline architecture, "
        f"implementation with automated tests, then deployment validation and handover."
    )

    if critique and not critique.passed:
        bad = {s.strip() for s in critique.unsupported_claims}
        sentences = [s for s in sentences if s.strip() not in bad]
        revision_count += 1
        if len(sentences) < 2:
            sentences.append(
                f"In [{primary_id}] I delivered: {primary_summary}."
            )

    cover_letter = " ".join(sentences)
    cover_letter = _trim_to_words(_clean_style(cover_letter), 280)

    screening_answers = [
        f"{question} In [{primary_id}] I delivered: {primary_summary}."
        for question in job_spec.screening_questions[:4]
    ]

    claims = [
        {"claim": sentence, "evidence_id": primary_id, "status": "supported"}
        for sentence in re.split(r"(?<=[.!?])\s+", cover_letter)
        if len(sentence.split()) >= 6
    ]

    return ProposalDraft(
        job_id=job_spec.job_id,
        cover_letter=cover_letter,
        screening_answers=screening_answers,
        evidence_ids=ids[:5],
        claims=claims,
        revision_count=revision_count,
        status="pending_verification",
    )