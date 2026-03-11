"""
Live View Router - DCV live view + screenshot fallback.
Generates fresh DCV URL on each request and redirects directly.
"""

import re
import logging
from fastapi import APIRouter, HTTPException
from fastapi.responses import Response, RedirectResponse

from app.services.browser_manager import browser_manager

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/runs", tags=["live-view"])

UUID_PATTERN = re.compile(
    r"^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$"
)


def _validate_run_id(run_id: str) -> None:
    if not UUID_PATTERN.match(run_id):
        raise HTTPException(status_code=400, detail="run_id must be a valid UUID")


@router.get("/{run_id}/live-view")
async def get_live_view(run_id: str):
    """Generate a fresh DCV URL and redirect the browser directly to it."""
    _validate_run_id(run_id)

    session = browser_manager.get_session(run_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    # Always generate a fresh URL — stored ones may be stale
    if session.agentcore_client:
        try:
            url = session.agentcore_client.generate_live_view_url(expires=300)
            logger.info(f"Fresh DCV URL for {run_id[:8]}: {url[:100]}...")
            return RedirectResponse(url=url)
        except Exception as e:
            logger.warning(f"DCV URL failed: {e}")

    raise HTTPException(status_code=503, detail="DCV live view not available")


@router.get("/{run_id}/dcv-url")
async def get_dcv_url(run_id: str):
    """Return raw DCV URL as JSON — frontend opens it directly with window.open()."""
    _validate_run_id(run_id)

    session = browser_manager.get_session(run_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    if session.agentcore_client:
        try:
            url = session.agentcore_client.generate_live_view_url(expires=300)
            logger.info(f"DCV URL for {run_id[:8]}: {url[:100]}...")
            return {"url": url}
        except Exception as e:
            logger.warning(f"DCV URL failed: {e}")
            return {"url": None, "error": str(e)}

    return {"url": None, "error": "No AgentCore client"}


@router.get("/{run_id}/screenshot")
async def get_screenshot(run_id: str):
    """Returns latest screenshot PNG."""
    _validate_run_id(run_id)
    png = await browser_manager.capture_screenshot(run_id)
    if png is None:
        png = browser_manager.get_screenshot(run_id)
    if png is None:
        return Response(content=b"", status_code=204)
    return Response(content=png, media_type="image/png")
