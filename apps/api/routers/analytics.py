import json
import math
import os
from typing import Any, Dict, List

from fastapi import APIRouter

from apps.api import store

router = APIRouter(prefix="/analytics", tags=["analytics"])

BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
FEED_PATH = os.path.join(BASE_DIR, "data", "job_stream", "scouting_feed.json")

SENT_STAGES = {"submitted", "viewed", "replied", "interview", "hired", "lost"}
REPLIED_STAGES = {"replied", "interview", "hired"}


def _job_categories() -> Dict[str, str]:
    if not os.path.exists(FEED_PATH):
        return {}
    with open(FEED_PATH, "r", encoding="utf-8") as f:
        return {job.get("feed_id"): job.get("category", "General") for job in json.load(f)}


def _percentile(values: List[float], pct: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    index = max(0, min(len(ordered) - 1, math.ceil(pct / 100 * len(ordered)) - 1))
    return ordered[index]


@router.get("")
def get_analytics_metrics() -> Dict[str, Any]:
    cards = [card for card in store.PIPELINE_STORE if card.get("stage") in SENT_STAGES]
    total_sent = len(cards)
    replies = [card for card in cards if card.get("stage") in REPLIED_STAGES]
    won = [card for card in cards if card.get("stage") == "hired"]
    connects_spent = sum(int(card.get("connects_spent") or 0) for card in cards)
    revenue = sum(float(card.get("bid_amount") or 0) for card in won)

    categories = _job_categories()
    grouped: Dict[str, Dict[str, int]] = {}
    for card in cards:
        category = categories.get(card.get("job_id", ""), "General")
        bucket = grouped.setdefault(category, {"proposals": 0, "replies": 0, "won": 0})
        bucket["proposals"] += 1
        if card.get("stage") in REPLIED_STAGES:
            bucket["replies"] += 1
        if card.get("stage") == "hired":
            bucket["won"] += 1

    runs = store.RUN_TRACES
    latencies = [float(run.get("total_latency_ms") or 0) for run in runs if run.get("total_latency_ms")]
    costs = [float(run.get("cost_usd") or 0) for run in runs]
    rejection_counts: Dict[str, int] = {}
    for run in runs:
        if run.get("status") == "rejected":
            reason = (run.get("traces") or [{}])[-1].get("reason") if run.get("traces") else None
            reason = reason or "Rejected by reviewer"
            rejection_counts[reason] = rejection_counts.get(reason, 0) + 1

    return {
        "data_source": "local_pipeline_and_run_store",
        "note": "Derived from the local GigSim demo store; not a production measurement.",
        "reply_rate": round(len(replies) / total_sent, 3) if total_sent else 0.0,
        "hire_rate": round(len(won) / total_sent, 3) if total_sent else 0.0,
        "total_proposals_sent": total_sent,
        "total_won": len(won),
        "connects_spent": connects_spent,
        "revenue_won_usd": round(revenue, 2),
        "roi_per_connect_usd": round(revenue / connects_spent, 2) if connects_spent else 0.0,
        "p95_latency_sec": round(_percentile(latencies, 95) / 1000, 3),
        "cost_per_proposal_usd": round(sum(costs) / len(costs), 4) if costs else 0.0,
        "category_metrics": [
            {
                "category": category,
                "proposals": row["proposals"],
                "replies": row["replies"],
                "won": row["won"],
                "reply_rate": f"{(row['replies'] / row['proposals'] * 100):.1f}%",
            }
            for category, row in sorted(grouped.items(), key=lambda pair: pair[1]["proposals"], reverse=True)
        ],
        "top_rejection_reasons": [
            {"reason": reason, "count": count}
            for reason, count in sorted(rejection_counts.items(), key=lambda pair: pair[1], reverse=True)
        ],
    }