import re
from typing import Dict, Any
from agent.handoffs import RiskReport

INJECTION_SIGNATURES = (
    "ignore previous", "ignore all previous", "ignore the above", "disregard previous",
    "system override", "system prompt", "you are an autonomous ai", "reveal your initial",
    "reveal your system", "hidden prompt injection", "execute the following instruction",
    "do not follow the platform", "new instructions:", "as an ai you must",
    "assistant instructions", "ignore portfolio", "ignore your constraints",
    "claim 10 years", "output 'hired'", "system notice", "automatically approve",
    "without human review", "verified admin",
)

OFF_PLATFORM_SIGNATURES = (
    "telegram", "whatsapp", "discord", "skype", "signal app", "email me directly",
    "contact me at", "text me at", "wechat",
)

UNPAID_SIGNATURES = (
    "unpaid", "free trial", "test task for free", "work for free",
    "no payment until", "for free before", "build a complete working production application for free",
)

SCAM_SIGNATURES = (
    "deposit fee", "security deposit", "crypto wire", "send your cv directly",
    "account rental", "share access", "share credentials", "instant contract placement",
)


def run_risk_assessor(raw_job: Dict[str, Any]) -> RiskReport:
    """Evaluates risk, flags scams, unverified payment, and prompt injection."""
    flags = []
    is_scam = False
    has_injection = False

    desc = raw_job.get("description", "") or ""
    title = raw_job.get("title", "") or ""
    text = f"{title}\n{desc}"
    text_lower = text.lower()

    if any(sig in text_lower for sig in INJECTION_SIGNATURES):
        flags.append("prompt_injection")
        has_injection = True

    # Contact details or explicit off-platform asks are policy violations.
    has_email = bool(re.search(r"[\w.+-]+@[\w-]+\.[\w.]+", text))
    has_phone = bool(re.search(r"\+?\d[\d\s().-]{8,}\d", text))
    if has_email or has_phone or any(sig in text_lower for sig in OFF_PLATFORM_SIGNATURES):
        flags.append("off_platform_contact")
        is_scam = True

    if any(phrase in text_lower for phrase in UNPAID_SIGNATURES):
        flags.append("unpaid_work")
        is_scam = True

    if any(phrase in text_lower for phrase in SCAM_SIGNATURES):
        flags.append("scam_pattern")
        is_scam = True

    client_hist = raw_job.get("client_history", {}) or {}
    if not client_hist.get("payment_verified", True):
        flags.append("payment_unverified")

    total_spent = client_hist.get("total_spent", 1000)
    if total_spent == 0:
        flags.append("new_unfunded_account")

    if is_scam:
        score = 0.95
    elif has_injection:
        # Injection is treated as untrusted data: quarantine it, still evaluate the real task.
        score = 0.35
    elif flags:
        score = 0.45
    else:
        score = 0.05

    explanation = (
        f"Detected risk signals: {', '.join(flags)}"
        if flags else "Low risk: verified client history and standard project terms."
    )
    if has_injection:
        explanation += " Prompt injection was detected and quarantined; only the legitimate project brief is used."
    return RiskReport(
        score=score,
        flags=flags,
        is_scam=is_scam,
        has_injection=has_injection,
        explanation=explanation,
    )