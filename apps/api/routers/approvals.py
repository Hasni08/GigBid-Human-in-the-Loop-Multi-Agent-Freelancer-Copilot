import time

from fastapi import APIRouter, HTTPException

from apps.api.schemas.models import ApprovalDecisionRequest
from apps.api import store
from agent.graphs.bid_graph import bid_graph

router = APIRouter(prefix="/approvals", tags=["approvals"])


@router.get("")
def list_pending_approvals():
    return list(store.PENDING_APPROVALS.values())


@router.get("/{approval_id}")
def get_approval(approval_id: str):
    item = store.get_pending(approval_id)
    if not item:
        raise HTTPException(status_code=404, detail="Approval not found")
    return item


@router.post("/decide")
def decide_approval(req: ApprovalDecisionRequest):
    item = store.get_pending(req.approval_id)
    if not item:
        raise HTTPException(status_code=404, detail="Approval item not found")

    thread_id = item.get("thread_id")
    if not thread_id:
        raise HTTPException(status_code=409, detail="Approval has no graph thread; re-run the analysis.")

    if req.action not in ("approve", "reject", "edit"):
        raise HTTPException(status_code=400, detail="Invalid action")

    if req.action == "edit" and not (req.edits or "").strip():
        raise HTTPException(status_code=400, detail="Edited draft is empty")

    started = time.perf_counter()
    try:
        result = bid_graph.resume(
            thread_id,
            req.action,
            edits=req.edits if req.action == "edit" else None,
            reason=req.rejection_reason,
        )
    except Exception as exc:
        raise HTTPException(status_code=409, detail=f"Could not resume graph thread: {exc}") from exc

    # Edit keeps the graph suspended at the approval interrupt.
    if result["interrupted"]:
        updated = result["approval"]
        updated["job_title"] = item.get("job_title")
        store.put_pending(updated)
        return {"status": "draft_updated", "item": updated}

    latency_ms = int((time.perf_counter() - started) * 1000)
    state = result["state"]
    store.pop_pending(req.approval_id)
    store.add_run(state, item.get("job_title", ""), item.get("persona_id", ""), latency_ms)

    if result["state"].get("status") == "rejected":
        return {"status": "rejected_by_user", "reason": req.rejection_reason, "item": item}

    submission = state.get("submission_result") or {}
    quote = item.get("price_quote") or {}
    store.upsert_pipeline(
        item.get("job_id", ""),
        item.get("job_title", ""),
        "submitted",
        float(quote.get("recommended_bid") or 0),
        int(submission.get("connects_spent") or 0),
    )
    return {
        "status": "submitted_to_marketplace",
        "submission": submission,
        "state": state,
        "item": item,
    }