"""
Execution Router - Run DB test cases one-by-one with live view, pause/resume, re-run.
"""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.services import execution_engine

router = APIRouter(prefix="/api/execution", tags=["execution"])


class StartRequest(BaseModel):
    target_id: str


class VerdictRequest(BaseModel):
    verdict: str  # pass, fail, skip


@router.post("/start")
async def start_execution(body: StartRequest):
    """Start executing all test cases for a target. Returns immediately with execution_id + live_view_url."""
    try:
        state = await execution_engine.start_execution(body.target_id)
        return {
            "execution_id": state.execution_id,
            "total": state.total,
            "status": state.status,
        }
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e) or repr(e))


@router.get("/{execution_id}/status")
async def get_status(execution_id: str):
    """Poll for execution progress. Returns per-test-case status, progress, failed queue."""
    status = execution_engine.get_execution_status(execution_id)
    if not status:
        raise HTTPException(status_code=404, detail="Execution not found")
    return status


@router.post("/{execution_id}/take-control")
async def take_control(execution_id: str):
    """Pause execution so human can intervene via DCV live view."""
    ok = await execution_engine.take_control(execution_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Execution not found")
    return {"status": "paused"}


@router.post("/{execution_id}/release-control")
async def release_control(execution_id: str):
    """Resume automated execution after human intervention."""
    ok = await execution_engine.release_control(execution_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Execution not found")
    return {"status": "running"}


@router.post("/{execution_id}/tc/{tc_id}/rerun")
async def rerun_test(execution_id: str, tc_id: str):
    """Re-run a specific test case (e.g. from failed queue)."""
    result = await execution_engine.rerun_test(execution_id, tc_id)
    if not result:
        raise HTTPException(status_code=404, detail="Execution or test case not found")
    return result


@router.post("/{execution_id}/tc/{tc_id}/verdict")
async def set_verdict(execution_id: str, tc_id: str, body: VerdictRequest):
    """Manually override test case result: pass, fail, or skip."""
    if body.verdict not in ("pass", "fail", "skip"):
        raise HTTPException(status_code=400, detail="Verdict must be pass, fail, or skip")
    result = await execution_engine.set_verdict(execution_id, tc_id, body.verdict)
    if not result:
        raise HTTPException(status_code=404, detail="Execution or test case not found")
    return result
