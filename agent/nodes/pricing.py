from typing import Dict, Any
from agent.handoffs import PriceQuote, JobSpec

def run_pricing_strategist(job_spec: JobSpec, raw_job: Dict[str, Any], persona_id: str) -> PriceQuote:
    """Proposes an optimal bid from client spend, market statistics, and connects cost."""
    floor = 65.0 if "ai" in persona_id else (55.0 if "full" in persona_id else 45.0)
    b_min = job_spec.budget_min or 500.0
    b_max = job_spec.budget_max or 1500.0
    
    # Target 75th percentile of budget for evidence-grounded proposals
    recommended = round(b_min + (b_max - b_min) * 0.75, 2)
    connects = raw_job.get("connects_cost", 8)
    
    # Calculate estimated value ratio
    expected_roi = recommended / max(1, (connects * 1.5))
    
    return PriceQuote(
        recommended_bid=recommended,
        pricing_type="fixed",
        floor_rate=floor,
        market_median=(b_min + b_max) / 2.0,
        connects_cost=connects,
        expected_roi_ratio=round(expected_roi, 1),
        explanation=f"Bid placed at ${recommended} based on client budget (${b_min}-${b_max}) and expected ROI factor of {round(expected_roi, 1)}x per Connect."
    )
