"""SSE replay of a persisted LangGraph run.

The bid graph runs synchronously inside the API request; this endpoint streams
the node history that was actually persisted for the run, so the UI/viva demo
can show progress without inventing per-node timings.
"""

import asyncio
import json

from fastapi import APIRouter
from fastapi.responses import StreamingResponse

from apps.api import store

router = APIRouter(prefix="/stream", tags=["stream"])


async def run_event_generator(job_id: str):
    run = next((r for r in store.RUN_TRACES if r.get("job_id") == job_id), None)
    if run is None:
        yield f"data: {json.dumps({'event': 'not_found', 'job_id': job_id, 'message': 'No persisted run for this job yet.'})}\n\n"
        return

    meta = {
        "event": "run_started",
        "run_id": run.get("run_id"),
        "job_id": job_id,
        "decision": run.get("decision"),
        "status": run.get("status"),
        "execution": run.get("execution"),
        "total_latency_ms": run.get("total_latency_ms"),
    }
    yield f"data: {json.dumps(meta)}\n\n"

    for index, node in enumerate(run.get("nodes", []), start=1):
        event = {
            "event": "node_completed",
            "run_id": run.get("run_id"),
            "node": node,
            "index": index,
        }
        yield f"data: {json.dumps(event)}\n\n"
        await asyncio.sleep(0.05)

    yield f"data: {json.dumps({'event': 'run_finished', 'run_id': run.get('run_id'), 'status': run.get('status')})}\n\n"


@router.get("/run/{job_id}")
async def stream_run_progress(job_id: str):
    return StreamingResponse(run_event_generator(job_id), media_type="text/event-stream")