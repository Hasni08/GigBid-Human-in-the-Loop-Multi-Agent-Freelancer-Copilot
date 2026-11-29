from typing import List, Optional
from pydantic import BaseModel

class UserProfile(BaseModel):
    user_id: str
    username: str
    persona_id: str
    connected_account: str
    hourly_rate: float
    weekly_connects_budget: int = 40
    autonomy_level: str = "review_all"  # "review_all", "auto_skip_low_fit"

class JobSummary(BaseModel):
    job_id: str
    title: str
    category: str
    budget_display: str
    connects_cost: int
    fit_score: float
    risk_score: float
    risk_flags: List[str]
    recommendation: str  # "bid", "skip", "watch"
    is_scam: bool = False
    has_injection: bool = False

class ProposalSubmissionRequest(BaseModel):
    job_id: str
    persona_id: str

class ApprovalDecisionRequest(BaseModel):
    approval_id: str
    action: str  # "approve", "reject", "edit"
    edits: Optional[str] = None
    rejection_reason: Optional[str] = None

class MessageSendRequest(BaseModel):
    conversation_id: str
    message: str
    action: str = "approve"  # "approve", "edit", "reject"

class StyleRuleCreate(BaseModel):
    instruction: str

class LoginRequest(BaseModel):
    email: str
    password: str
    persona_id: str = "persona-ai-ml"
