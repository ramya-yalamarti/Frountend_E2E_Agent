"""
Browser Manager - Local headed Chromium for live view.

Launches a visible browser window on your screen so you can watch
tests execute in real time. Like manager's --live --local mode.

LIFECYCLE:
- create_session(run_id): Launch headed Chromium
- close_session(run_id): Close browser when run ends
"""

import time
import logging
import threading
from typing import Optional, Dict, Any
from dataclasses import dataclass

from playwright.async_api import async_playwright, Browser, BrowserContext, Page, Playwright
from app.config import settings

logger = logging.getLogger(__name__)


@dataclass
class BrowserSession:
    """Represents an active browser session."""
    session_id: str
    run_id: str
    playwright: Optional[Playwright] = None
    browser: Optional[Browser] = None
    context: Optional[BrowserContext] = None
    page: Optional[Page] = None
    mode: str = "local"


class BrowserManager:
    """Manages local headed browser sessions — you watch tests on your screen."""

    def __init__(self):
        self.sessions: Dict[str, BrowserSession] = {}
        self._lock = threading.Lock()

    async def create_session(self, run_id: str, **kwargs) -> BrowserSession:
        """Launch a visible local Chromium browser."""
        session_id = f"run_{run_id[:8]}_{int(time.time())}"

        logger.info(f"Launching headed Chromium for run {run_id[:8]}")

        pw = await async_playwright().start()
        browser = await pw.chromium.launch(
            headless=False,
            args=[
                "--disable-blink-features=AutomationControlled",
                f"--window-size={settings.VIEWPORT_WIDTH},{settings.VIEWPORT_HEIGHT}",
            ],
        )
        context = await browser.new_context(
            viewport={"width": settings.VIEWPORT_WIDTH, "height": settings.VIEWPORT_HEIGHT}
        )
        page = await context.new_page()
        page.set_default_timeout(settings.BROWSER_TIMEOUT)

        session = BrowserSession(
            session_id=session_id,
            run_id=run_id,
            playwright=pw,
            browser=browser,
            context=context,
            page=page,
            mode="local",
        )

        with self._lock:
            self.sessions[run_id] = session

        logger.info(f"Headed Chromium launched — watch your screen! Viewport {settings.VIEWPORT_WIDTH}x{settings.VIEWPORT_HEIGHT}")
        return session

    def get_session(self, run_id: str) -> Optional[BrowserSession]:
        with self._lock:
            return self.sessions.get(run_id)

    async def close_session(self, run_id: str):
        """Close and clean up a browser session."""
        with self._lock:
            session = self.sessions.pop(run_id, None)

        if not session:
            return

        try:
            if session.page and not session.page.is_closed():
                await session.page.close()
        except Exception:
            pass

        try:
            if session.browser:
                await session.browser.close()
        except Exception:
            pass

        try:
            if session.playwright:
                await session.playwright.stop()
        except Exception:
            pass

        logger.info(f"Browser closed for run {run_id[:8]}")

    async def cleanup_all(self):
        """Clean up all sessions."""
        with self._lock:
            run_ids = list(self.sessions.keys())
        for run_id in run_ids:
            await self.close_session(run_id)


# Singleton
browser_manager = BrowserManager()
