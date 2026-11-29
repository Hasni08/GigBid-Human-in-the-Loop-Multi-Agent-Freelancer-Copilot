import re
from agent.handoffs import ComplianceVerdict, ProposalDraft

GUARANTEE_PATTERNS = (
    "guarantee", "guaranteed", "100% success", "zero bugs guaranteed",
    "money back", "risk-free", "will definitely",
)
OFF_PLATFORM_PATTERNS = (
    "telegram", "whatsapp", "discord", "skype", "signal app", "wechat",
)


def run_compliance_guard(draft: ProposalDraft) -> ComplianceVerdict:
    """Enforces marketplace policy: no off-platform contact, no unfulfillable guarantees."""
    violations = []
    text = draft.cover_letter
    original = text

    email_pattern = r"[\w.+-]+@[\w-]+\.[\w.]+"
    phone_pattern = r"\+?\d[\d\s().-]{8,}\d"
    has_contact = bool(re.search(email_pattern, text) or re.search(phone_pattern, text))
    if any(word in text.lower() for word in OFF_PLATFORM_PATTERNS):
        has_contact = True
    if has_contact:
        violations.append("Detected direct/off-platform contact information.")
        text = re.sub(email_pattern, "[contact removed]", text)
        text = re.sub(phone_pattern, "[phone removed]", text)

    has_guarantee = any(phrase in text.lower() for phrase in GUARANTEE_PATTERNS)
    if has_guarantee:
        violations.append("Detected an unfulfillable performance guarantee.")
        for phrase in GUARANTEE_PATTERNS:
            text = re.sub(re.escape(phrase), "aim to", text, flags=re.IGNORECASE)

    text = re.sub(r"\s{2,}", " ", text).strip()
    compliant = len(violations) == 0
    if text != original:
        draft.cover_letter = text
        draft.status = "compliance_sanitized"

    return ComplianceVerdict(
        compliant=compliant,
        policy_violations=violations,
        has_contact_info=has_contact,
        has_unsupported_guarantees=has_guarantee,
        sanitized_draft=text,
        reason=(
            "Passed all marketplace policy compliance rules."
            if compliant else f"Sanitized violations: {', '.join(violations)}"
        ),
    )