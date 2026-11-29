"""
Promotion rules enforcing discipline over long-term memory updates.
Raw model or tool outputs NEVER enter long-term memory directly.
"""

def should_promote_style_edit(original: str, edited: str) -> bool:
    """Returns True only if the user made substantive stylistic edits."""
    if not edited or original == edited:
        return False
    # Check length difference or forbidden buzzwords removed
    buzzwords = ["passionate", "guru", "ninja", "rockstar", "guarantee"]
    orig_lower = original.lower()
    edit_lower = edited.lower()
    for bw in buzzwords:
        if bw in orig_lower and bw not in edit_lower:
            return True
    return len(original) != len(edited)

def should_promote_outcome(outcome: str, client_reply: bool) -> bool:
    """Promotes to outcome memory only if proposal won or received an interview reply."""
    return outcome in ["won", "replied"] or client_reply
