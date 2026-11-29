from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field

class JobSpec(BaseModel):
    job_id: str
    title: str
    category: str = "General"
    description: str = ""
    deliverables: List[str] = Field(default_factory=list)
    required_skills: List[str] = Field(default_factory=list)
    budget_min: Optional[float] = None
    budget_max: Optional[float] = None
    job_type: str = "fixed"  # fixed or hourly
    duration_days: Optional[int] = 14
    screening_questions: List[str] = Field(default_factory=list)
    hidden_needs: List[str] = Field(default_factory=list)

class RiskReport(BaseModel):
    score: float = Field(ge=0.0, le=1.0)
    flags: List[str] = Field(default_factory=list)
    is_scam: bool = False
    has_injection: bool = False
    explanation: str

class FitReport(BaseModel):
    score: float = Field(ge=0.0, le=1.0)
    matched_skills: List[str] = Field(default_factory=list)
    missing_skills: List[str] = Field(default_factory=list)
    evidence_ids: List[str] = Field(default_factory=list)
    # One entry per requirement: which portfolio items prove it.
    requirement_matrix: List[Dict[str, Any]] = Field(default_factory=list)
    reasoning: str = ""

class BidDecision(BaseModel):
    decision: str  # "bid", "skip", "watch"
    confidence: float = Field(ge=0.0, le=1.0)
    rationale: str
    auto_skipped: bool = False

class PriceQuote(BaseModel):
    recommended_bid: float
    pricing_type: str = "fixed"
    floor_rate: float
    market_median: float
    connects_cost: int
    expected_roi_ratio: float
    explanation: str

class ProposalDraft(BaseModel):
    job_id: str
    cover_letter: str
    screening_answers: List[str] = Field(default_factory=list)
    evidence_ids: List[str] = Field(default_factory=list)
    claims: List[Dict[str, Any]] = Field(default_factory=list)  # claim, evidence_id, status
    revision_count: int = 0
    status: str = "pending_verification"

class Critique(BaseModel):
    passed: bool
    grounding_score: float = Field(ge=0.0, le=1.0)
    unsupported_claims: List[str] = Field(default_factory=list)
    issues: List[str] = Field(default_factory=list)
    suggested_improvements: str = ""
    can_retry: bool = True

class ComplianceVerdict(BaseModel):
    compliant: bool
    policy_violations: List[str] = Field(default_factory=list)
    has_contact_info: bool = False
    has_unsupported_guarantees: bool = False
    sanitized_draft: Optional[str] = None
    reason: str = "Passed compliance checks"
