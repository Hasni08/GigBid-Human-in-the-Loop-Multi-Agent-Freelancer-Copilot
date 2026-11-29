from typing import TypedDict, List, Dict, Any, Optional, Annotated
import operator
from agent.handoffs import (
    JobSpec, RiskReport, FitReport, BidDecision,
    PriceQuote, ProposalDraft, Critique, ComplianceVerdict
)

def merge_lists(left: List[Any], right: List[Any]) -> List[Any]:
    """Reducer that combines lists without duplicates."""
    res = list(left) if left else []
    for item in (right or []):
        if item not in res:
            res.append(item)
    return res

def merge_dict(left: Dict[str, Any], right: Dict[str, Any]) -> Dict[str, Any]:
    """Reducer for merging dict updates."""
    res = dict(left) if left else {}
    res.update(right or {})
    return res

class BidGraphState(TypedDict, total=False):
    # Job context
    job_id: str
    raw_job: Dict[str, Any]
    persona_id: str
    thread_id: str

    # Parallel analysis outputs
    job_spec: Optional[JobSpec]
    risk_report: Optional[RiskReport]
    fit_report: Optional[FitReport]
    evidence_items: List[Dict[str, Any]]

    # Decision and pricing
    bid_decision: Optional[BidDecision]
    price_quote: Optional[PriceQuote]
    skip_reason: Optional[str]

    # Drafting and verification
    proposal_draft: Optional[ProposalDraft]
    critique: Optional[Critique]
    compliance_verdict: Optional[ComplianceVerdict]
    revision_count: int

    # Human approval payload & status
    approval_action: Optional[str]
    human_edits: Optional[str]
    human_rejection_reason: Optional[str]
    is_interrupted: bool
    submission_result: Optional[Dict[str, Any]]

    # Execution traces and audit trail
    node_history: Annotated[List[str], operator.add]
    execution_traces: Annotated[List[Dict[str, Any]], operator.add]
    step_count: int
    token_usage: Dict[str, int]
    status: str  # in_progress, awaiting_approval, approved, submitted, rejected, skipped, blocked, failed

class ConversationGraphState(TypedDict, total=False):
    conversation_id: str
    client_id: str
    job_id: str
    persona_id: str
    messages: List[Dict[str, Any]]
    latest_client_message: str
    intent_classification: str  # question, negotiation, interview_request, scam_signal
    draft_response: Optional[str]
    proposed_slots: List[str]
    human_approved: Optional[bool]
    human_edits: Optional[str]
    status: str
    execution_traces: Annotated[List[Dict[str, Any]], operator.add]
