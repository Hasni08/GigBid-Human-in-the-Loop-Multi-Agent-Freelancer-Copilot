import os
import sqlite3
import threading
import uuid
from typing import Any, Dict, List, Optional

import yaml
from langgraph.graph import StateGraph, START, END
from langgraph.types import interrupt, Command
from langgraph.checkpoint.memory import InMemorySaver

from agent.state import BidGraphState
from agent.handoffs import BidDecision
from agent.nodes.analyst import run_analyst
from agent.nodes.risk_assessor import run_risk_assessor
from agent.nodes.fit_matcher import run_fit_matcher, load_persona_evidence
from agent.nodes.pricing import run_pricing_strategist
from agent.nodes.writer import run_proposal_writer
from agent.nodes.verifier import run_claim_verifier
from agent.nodes.critic import run_critic
from agent.nodes.compliance import run_compliance_guard
from agent.memory.store import MemoryStore
from agent.marketplace_port import get_marketplace_adapter

BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
CHECKPOINT_DIR = os.path.join(BASE_DIR, "data", "processed", "checkpoints")
os.makedirs(CHECKPOINT_DIR, exist_ok=True)

_memory = MemoryStore(os.path.join(BASE_DIR, "data", "processed", "memory"))
_invoke_lock = threading.RLock()


def load_config() -> Dict[str, Any]:
    config_file = os.path.join(BASE_DIR, "agent", "config.yaml")
    if os.path.exists(config_file):
        with open(config_file, "r", encoding="utf-8") as f:
            return yaml.safe_load(f) or {}
    return {}


CONFIG = load_config()
BUDGETS = CONFIG.get("budgets", {})
THRESHOLDS = CONFIG.get("thresholds", {})
MAX_CRITIC_LOOPS = int(BUDGETS.get("max_critic_loops", 2))
MIN_FIT = float(THRESHOLDS.get("min_fit_score_to_bid", 0.40))
MAX_RISK = float(THRESHOLDS.get("max_risk_score_to_bid", 0.40))


def _dump(model: Any) -> Any:
    if model is None:
        return None
    if hasattr(model, "model_dump"):
        return model.model_dump()
    return model


def _trace(node: str, **extra: Any) -> Dict[str, Any]:
    return {"node": node, "status": "ok", **extra}


# ---------------------------------------------------------------------------
# Nodes
# ---------------------------------------------------------------------------

def scout_node(state: BidGraphState) -> Dict[str, Any]:
    raw = state.get("raw_job", {}) or {}
    duplicate = bool(raw.get("is_duplicate"))
    return {
        "node_history": ["scout"],
        "execution_traces": [_trace("scout", duplicate=duplicate, job_id=state.get("job_id"))],
    }


def analyst_node(state: BidGraphState) -> Dict[str, Any]:
    spec = run_analyst(state["raw_job"])
    return {
        "job_spec": spec,
        "node_history": ["job_analyst"],
        "execution_traces": [_trace("job_analyst", deliverables=len(spec.deliverables))],
    }


def risk_node(state: BidGraphState) -> Dict[str, Any]:
    report = run_risk_assessor(state["raw_job"])
    return {
        "risk_report": report,
        "node_history": ["risk_assessor"],
        "execution_traces": [_trace("risk_assessor", risk_score=report.score, flags=report.flags)],
    }


def fit_node(state: BidGraphState) -> Dict[str, Any]:
    persona_id = state.get("persona_id", "persona-ai-ml")
    evidence = load_persona_evidence(persona_id)
    spec = run_analyst(state["raw_job"])
    report = run_fit_matcher(spec.model_dump(), persona_id)
    return {
        "fit_report": report,
        "evidence_items": evidence,
        "node_history": ["fit_matcher"],
        "execution_traces": [_trace("fit_matcher", fit_score=report.score, evidence_ids=report.evidence_ids[:3])],
    }


def decision_node(state: BidGraphState) -> Dict[str, Any]:
    raw = state.get("raw_job", {}) or {}
    risk = state.get("risk_report")
    fit = state.get("fit_report")

    if raw.get("is_duplicate"):
        decision = BidDecision(
            decision="skip", confidence=0.99,
            rationale=f"Duplicate posting of {raw.get('duplicate_of', 'an earlier job')}.",
        )
        reason = "Duplicate job posting (Scout deduplication)."
    elif risk and risk.is_scam:
        decision = BidDecision(
            decision="skip", confidence=0.99,
            rationale=f"Risk flags: {', '.join(risk.flags) or 'policy violation'}.",
        )
        reason = f"Risk Assessor flagged this post: {', '.join(risk.flags)}."
    elif risk and risk.score > MAX_RISK:
        decision = BidDecision(
            decision="skip", confidence=0.9,
            rationale=f"Risk score {risk.score:.2f} exceeds the {MAX_RISK:.2f} ceiling.",
        )
        reason = f"Risk score {risk.score:.2f} is above the bidding ceiling."
    elif fit and fit.score < MIN_FIT:
        decision = BidDecision(
            decision="skip", confidence=0.9,
            rationale=f"Portfolio fit {fit.score:.2f} is below the {MIN_FIT:.2f} threshold.",
        )
        reason = (
            f"Low portfolio fit ({int(fit.score * 100)}%). Missing evidence for: "
            f"{', '.join(fit.missing_skills[:4]) or 'the required stack'}."
        )
    else:
        decision = BidDecision(
            decision="bid", confidence=0.92,
            rationale=f"Fit {fit.score if fit else 0:.2f} and a clean risk profile.",
        )
        reason = None

    return {
        "bid_decision": decision,
        "skip_reason": reason,
        "status": "skipped" if decision.decision == "skip" else "in_progress",
        "node_history": ["bid_decision"],
        "execution_traces": [_trace("bid_decision", decision=decision.decision, rationale=decision.rationale)],
    }


def pricing_node(state: BidGraphState) -> Dict[str, Any]:
    quote = run_pricing_strategist(
        state["job_spec"], state["raw_job"], state.get("persona_id", "persona-ai-ml")
    )
    return {
        "price_quote": quote,
        "node_history": ["pricing_strategist"],
        "execution_traces": [_trace("pricing_strategist", bid=quote.recommended_bid, connects=quote.connects_cost)],
    }


def writer_node(state: BidGraphState) -> Dict[str, Any]:
    draft = run_proposal_writer(
        state["job_spec"],
        state["fit_report"],
        state.get("persona_id", "persona-ai-ml"),
        state.get("evidence_items", []),
        critique=state.get("critique"),
        style_rules=_memory.get_style_rules(),
        revision_count=int(state.get("revision_count", 0)),
    )
    return {
        "proposal_draft": draft,
        "revision_count": draft.revision_count,
        "node_history": [f"proposal_writer_r{draft.revision_count}"],
        "execution_traces": [_trace("proposal_writer", words=len(draft.cover_letter.split()), revision=draft.revision_count)],
    }


def verifier_node(state: BidGraphState) -> Dict[str, Any]:
    draft = run_claim_verifier(state["proposal_draft"], state.get("evidence_items", []))
    unsupported = sum(1 for c in draft.claims if c.get("status") == "unsupported")
    return {
        "proposal_draft": draft,
        "node_history": ["claim_verifier"],
        "execution_traces": [_trace("claim_verifier", claims=len(draft.claims), unsupported=unsupported)],
    }


def critic_node(state: BidGraphState) -> Dict[str, Any]:
    critique = run_critic(
        state["proposal_draft"],
        int(state.get("revision_count", 0)),
        max_loops=MAX_CRITIC_LOOPS,
    )
    return {
        "critique": critique,
        "node_history": ["critic"],
        "execution_traces": [_trace("critic", passed=critique.passed, issues=critique.issues, can_retry=critique.can_retry)],
    }


def compliance_node(state: BidGraphState) -> Dict[str, Any]:
    verdict = run_compliance_guard(state["proposal_draft"])
    return {
        "compliance_verdict": verdict,
        "status": "awaiting_approval",
        "node_history": ["compliance_guard"],
        "execution_traces": [_trace("compliance_guard", compliant=verdict.compliant, violations=verdict.policy_violations)],
    }


def _evidence_details(state: BidGraphState, draft: Optional[Any]) -> List[Dict[str, Any]]:
    items = {e.get("evidence_id"): e for e in state.get("evidence_items", []) or []}
    wanted = list((_dump(draft) or {}).get("evidence_ids", [])) if draft else []
    ordered = [items[i] for i in wanted if i in items]
    for item in state.get("evidence_items", []) or []:
        if item not in ordered:
            ordered.append(item)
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
        for e in ordered[:8]
    ]


def _approval_payload(state: BidGraphState, draft: Any, compliance: Any,
                      style_rule: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    quote = state.get("price_quote")
    adapter = get_marketplace_adapter()
    bid = quote.recommended_bid if quote else 0
    connects = quote.connects_cost if quote else int((state.get("raw_job") or {}).get("connects_cost", 8))
    dry_run = adapter.create_proposal_draft(
        state.get("job_id", ""), draft.cover_letter, bid,
        f"dryrun-{state.get('thread_id', '')}", dry_run=True, connects_cost=connects,
    )
    return {
        "approval_id": f"APPR-{state.get('job_id')}-{str(state.get('thread_id', ''))[-8:]}",
        "thread_id": state.get("thread_id"),
        "job_id": state.get("job_id"),
        "job_title": (state.get("job_spec").title if state.get("job_spec") else ""),
        "persona_id": state.get("persona_id"),
        "status": "awaiting_approval",
        "draft": _dump(draft),
        "price_quote": _dump(quote),
        "fit_report": _dump(state.get("fit_report")),
        "risk_report": _dump(state.get("risk_report")),
        "critique": _dump(state.get("critique")),
        "compliance_verdict": _dump(compliance),
        "dry_run_preview": {
            **dry_run,
            "cover_letter": draft.cover_letter,
            "screening_answers": draft.screening_answers,
            "is_dry_run": True,
        },
        "evidence_details": _evidence_details(state, draft),
        "style_memory": _memory.get_style_rules(),
        "promoted_style_rule": style_rule,
        "node_history": state.get("node_history", []),
    }


def approval_node(state: BidGraphState) -> Dict[str, Any]:
    draft = state["proposal_draft"]
    compliance = state.get("compliance_verdict") or run_compliance_guard(draft)
    style_rule = None

    decision = interrupt(_approval_payload(state, draft, compliance))
    while isinstance(decision, dict) and decision.get("action") == "edit":
        edits = decision.get("edits") or ""
        if edits and edits.strip() != draft.cover_letter.strip():
            style_rule = _memory.promote_style_rule(draft.cover_letter, edits)
            draft.cover_letter = edits
            draft.status = "user_edited"
        compliance = run_compliance_guard(draft)
        decision = interrupt(_approval_payload(state, draft, compliance, style_rule))

    action = (decision or {}).get("action", "reject")
    if action == "approve":
        return {
            "approval_action": "approve",
            "proposal_draft": draft,
            "compliance_verdict": compliance,
            "status": "approved",
            "node_history": ["human_approval_interrupt"],
            "execution_traces": [_trace("human_approval_interrupt", action="approve")],
        }
    return {
        "approval_action": "reject",
        "human_rejection_reason": (decision or {}).get("reason", "Rejected by user."),
        "proposal_draft": draft,
        "status": "rejected",
        "node_history": ["human_approval_interrupt"],
        "execution_traces": [_trace("human_approval_interrupt", action="reject")],
    }


def submit_node(state: BidGraphState) -> Dict[str, Any]:
    draft = state["proposal_draft"]
    quote = state.get("price_quote")
    adapter = get_marketplace_adapter()
    key = state.get("thread_id") or f"{state.get('job_id')}:{state.get('persona_id')}"
    draft_result = adapter.create_proposal_draft(
        state.get("job_id", ""), draft.cover_letter,
        quote.recommended_bid if quote else 0, key,
        connects_cost=quote.connects_cost if quote else 8,
    )
    result = adapter.submit_proposal(draft_result.get("draft_id", ""), key)
    return {
        "submission_result": result,
        "status": "submitted",
        "node_history": ["marketplace_submit"],
        "execution_traces": [_trace("marketplace_submit", submission_id=result.get("submission_id"), connects_spent=result.get("connects_spent"))],
    }


# ---------------------------------------------------------------------------
# Routing
# ---------------------------------------------------------------------------

def route_decision(state: BidGraphState) -> str:
    decision = state.get("bid_decision")
    return "pricing" if decision and decision.decision == "bid" else "end"


def route_critic(state: BidGraphState) -> str:
    critique = state.get("critique")
    if critique and not critique.passed and critique.can_retry:
        return "writer"
    return "compliance"


def route_approval(state: BidGraphState) -> str:
    return "submit" if state.get("approval_action") == "approve" else "end"


# ---------------------------------------------------------------------------
# Compile graph with a durable SQLite checkpointer
# ---------------------------------------------------------------------------

def _build_checkpointer():
    try:
        from langgraph.checkpoint.sqlite import SqliteSaver
        from langgraph.checkpoint.serde.jsonplus import JsonPlusSerializer
        serde = JsonPlusSerializer(allowed_msgpack_modules=[
            ("agent.handoffs", name) for name in (
                "JobSpec", "RiskReport", "FitReport", "BidDecision", "PriceQuote",
                "ProposalDraft", "Critique", "ComplianceVerdict",
            )
        ])
        conn = sqlite3.connect(os.path.join(CHECKPOINT_DIR, "gigbid.sqlite"), check_same_thread=False)
        return SqliteSaver(conn, serde=serde)
    except Exception:
        return InMemorySaver()


def build_graph():
    builder = StateGraph(BidGraphState)
    builder.add_node("scout", scout_node)
    builder.add_node("job_analyst", analyst_node)
    builder.add_node("risk_assessor", risk_node)
    builder.add_node("fit_matcher", fit_node)
    builder.add_node("bid_decision", decision_node)
    builder.add_node("pricing", pricing_node)
    builder.add_node("writer", writer_node)
    builder.add_node("verifier", verifier_node)
    builder.add_node("critic", critic_node)
    builder.add_node("compliance", compliance_node)
    builder.add_node("approval", approval_node)
    builder.add_node("submit", submit_node)

    builder.add_edge(START, "scout")
    # Parallel fan-out: three analyses start together, join at bid_decision.
    builder.add_edge("scout", "job_analyst")
    builder.add_edge("scout", "risk_assessor")
    builder.add_edge("scout", "fit_matcher")
    builder.add_edge("job_analyst", "bid_decision")
    builder.add_edge("risk_assessor", "bid_decision")
    builder.add_edge("fit_matcher", "bid_decision")

    builder.add_conditional_edges("bid_decision", route_decision, {"pricing": "pricing", "end": END})
    builder.add_edge("pricing", "writer")
    builder.add_edge("writer", "verifier")
    builder.add_edge("verifier", "critic")
    builder.add_conditional_edges("critic", route_critic, {"writer": "writer", "compliance": "compliance"})
    builder.add_edge("compliance", "approval")
    builder.add_conditional_edges("approval", route_approval, {"submit": "submit", "end": END})
    builder.add_edge("submit", END)
    return builder.compile(checkpointer=_build_checkpointer())


class BidGraphWorkflow:
    """Starts and resumes the interruptible bid graph, one thread per job."""

    def __init__(self):
        self.graph = build_graph()

    @staticmethod
    def new_thread_id(job_id: str, persona_id: str) -> str:
        return f"bid-{job_id}-{persona_id}-{uuid.uuid4().hex[:8]}"

    def start(self, raw_job: Dict[str, Any], persona_id: str, thread_id: Optional[str] = None) -> Dict[str, Any]:
        job_id = raw_job.get("job_id", raw_job.get("feed_id", "JOB-1"))
        thread_id = thread_id or self.new_thread_id(job_id, persona_id)
        initial: BidGraphState = {
            "job_id": job_id,
            "raw_job": raw_job,
            "persona_id": persona_id,
            "thread_id": thread_id,
            "node_history": [],
            "execution_traces": [],
            "revision_count": 0,
            "step_count": 0,
            "token_usage": {"input": 0, "output": 0},
            "status": "in_progress",
        }
        config = {"configurable": {"thread_id": thread_id}}
        with _invoke_lock:
            result = self.graph.invoke(initial, config=config)
            snapshot = dict(self.graph.get_state(config).values or {})
        return self._result(result, thread_id, snapshot)

    def resume(self, thread_id: str, action: str, edits: Optional[str] = None,
               reason: Optional[str] = None) -> Dict[str, Any]:
        resume_value: Dict[str, Any] = {"action": action}
        if edits is not None:
            resume_value["edits"] = edits
        if reason is not None:
            resume_value["reason"] = reason
        config = {"configurable": {"thread_id": thread_id}}
        with _invoke_lock:
            result = self.graph.invoke(Command(resume=resume_value), config=config)
            snapshot = dict(self.graph.get_state(config).values or {})
        return self._result(result, thread_id, snapshot)

    def state(self, thread_id: str) -> Dict[str, Any]:
        config = {"configurable": {"thread_id": thread_id}}
        snapshot = self.graph.get_state(config)
        return dict(snapshot.values or {})

    @staticmethod
    def _result(result: Dict[str, Any], thread_id: str,
                snapshot: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        snapshot = snapshot or {}
        interrupts = result.get("__interrupt__") or []
        if interrupts:
            payload = getattr(interrupts[0], "value", None)
            payload = dict(payload or {})
            payload["thread_id"] = thread_id
            payload["interrupted"] = True
            payload.setdefault("job_id", snapshot.get("job_id"))
            payload.setdefault("persona_id", snapshot.get("persona_id"))
            payload.setdefault("bid_decision", _dump(snapshot.get("bid_decision")))
            return {"thread_id": thread_id, "interrupted": True, "approval": payload, "state": payload}
        state = {k: v for k, v in result.items() if k != "__interrupt__"}
        return {
            "thread_id": thread_id,
            "interrupted": False,
            "approval": None,
            "state": {
                "job_id": state.get("job_id") or snapshot.get("job_id"),
                "persona_id": state.get("persona_id") or snapshot.get("persona_id"),
                "thread_id": thread_id,
                "status": state.get("status"),
                "skip_reason": state.get("skip_reason"),
                "job_spec": _dump(state.get("job_spec")),
                "risk_report": _dump(state.get("risk_report")),
                "fit_report": _dump(state.get("fit_report")),
                "bid_decision": _dump(state.get("bid_decision") or snapshot.get("bid_decision")),
                "price_quote": _dump(state.get("price_quote")),
                "proposal_draft": _dump(state.get("proposal_draft")),
                "critique": _dump(state.get("critique")),
                "compliance_verdict": _dump(state.get("compliance_verdict")),
                "submission_result": state.get("submission_result"),
                "node_history": state.get("node_history", []),
                "execution_traces": state.get("execution_traces", []),
            },
        }


bid_graph = BidGraphWorkflow()