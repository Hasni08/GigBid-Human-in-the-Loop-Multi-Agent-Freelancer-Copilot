import re
from typing import List, Dict, Any


def split_into_atomic_claims(text: str) -> List[str]:
    """Splits proposal text into individual factual sentences/claims."""
    sentences = re.split(r"(?<=[.!?])\s+", text.strip())
    claims = []
    for sentence in sentences:
        cleaned = sentence.strip()
        if len(cleaned) <= 15:
            continue
        if cleaned.startswith(("Best regards", "Sincerely", "Regards", "Thank you,")):
            continue
        claims.append(cleaned)
    return claims


def _evidence_text(item: Dict[str, Any]) -> str:
    return (
        f"{item.get('title', '')} {item.get('summary', '')} "
        f"{' '.join(item.get('skills', []))} {item.get('outcome', '')}"
    ).lower()


def verify_claims(draft: str, evidence: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Labels every claim supported / partly supported / unsupported and strips unsupported ones."""
    claims = split_into_atomic_claims(draft)

    verified_claims = []
    supported_sentences = []
    unsupported_count = 0
    evidence_ids = {item.get("evidence_id", "").lower() for item in evidence if item.get("evidence_id")}

    for claim in claims:
        claim_lower = claim.lower()
        words = [w for w in re.findall(r"\b\w+\b", claim_lower) if len(w) > 3]

        best_item = None
        best_ratio = 0.0
        for item in evidence:
            text = _evidence_text(item)
            overlap = sum(1 for w in words if w in text)
            ratio = overlap / max(1, len(words))
            if ratio > best_ratio:
                best_ratio = ratio
                best_item = item

        cites_evidence = any(f"[{eid}]" in claim_lower for eid in evidence_ids if eid)
        if cites_evidence or best_ratio >= 0.35:
            status = "supported"
            supported_sentences.append(claim)
        elif best_ratio >= 0.18:
            status = "partly_supported"
            supported_sentences.append(claim)
        else:
            status = "unsupported"
            unsupported_count += 1

        verified_claims.append({
            "claim": claim,
            "status": status,
            "overlap_ratio": round(best_ratio, 2),
            "evidence_id": best_item.get("evidence_id") if best_item else None,
        })

    sanitized = " ".join(supported_sentences).strip()
    if not sanitized:
        sanitized = draft

    return {
        "verified_claims": verified_claims,
        "total_claims": len(claims),
        "unsupported_claims_count": unsupported_count,
        "unsupported_rate": round(unsupported_count / max(1, len(claims)), 3),
        "sanitized_draft": sanitized,
        "passed": unsupported_count == 0,
    }