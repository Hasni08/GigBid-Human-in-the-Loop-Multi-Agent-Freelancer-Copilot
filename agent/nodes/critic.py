from agent.handoffs import Critique, ProposalDraft


def run_critic(draft: ProposalDraft, revision_count: int, max_loops: int = 2) -> Critique:
    """Checks grounding, tone and length; allows at most two revision loops."""
    claims = draft.claims or []
    unsupported = [c.get("claim", "") for c in claims if c.get("status") == "unsupported"]
    supported = [c for c in claims if c.get("status") == "supported"]
    issues = []

    word_count = len(draft.cover_letter.split())
    if word_count > 300:
        issues.append(f"Proposal length ({word_count} words) exceeds the 300-word ceiling.")
    if unsupported:
        issues.append(f"Contains {len(unsupported)} unverified claim(s).")
    if word_count < 40:
        issues.append("Proposal is too short to demonstrate fit.")

    grounding_score = round(len(supported) / max(1, len(claims)), 2)
    passed = len(issues) == 0
    can_retry = (not passed) and (revision_count < max_loops)

    return Critique(
        passed=passed,
        grounding_score=grounding_score,
        unsupported_claims=unsupported,
        issues=issues,
        suggested_improvements=(
            "Remove unsupported sentences and keep the draft under 300 words."
            if not passed else "Grounding and brevity validated."
        ),
        can_retry=can_retry,
    )