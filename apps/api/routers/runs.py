from fastapi import APIRouter, HTTPException
from typing import Any, Dict, List

from apps.api import store

router = APIRouter(prefix="/runs", tags=["runs"])


@router.get("")
def list_runs() -> List[Dict[str, Any]]:
    return store.RUN_TRACES


@router.get("/{run_id}")
def get_run(run_id: str) -> Dict[str, Any]:
    for run in store.RUN_TRACES:
        if run["run_id"] == run_id:
            return run
    raise HTTPException(status_code=404, detail="Run not found")