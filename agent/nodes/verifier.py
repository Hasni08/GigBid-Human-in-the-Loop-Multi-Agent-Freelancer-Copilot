from typing import List, Dict, Any
from agent.handoffs import ProposalDraft
from rag.verify import verify_claims

def run_claim_verifier(draft: ProposalDraft, evidence_items: List[Dict[str, Any]]) -> ProposalDraft:
    """Verifies every factual claim in the proposal draft against retrieved evidence."""
    res = verify_claims(draft.cover_letter, evidence_items)
    
    draft.claims = res.get("verified_claims", [])
    if not res.get("passed", False):
        # Sanitize draft by removing unsupported claims before Critic sees it
        draft.cover_letter = res.get("sanitized_draft", draft.cover_letter)
        draft.status = "claims_sanitized"
    else:
        draft.status = "claims_verified"
        
    return draft
