"""
Execution Engine - Runs DB test cases one-by-one through a headed local browser.
You watch the Chromium window on your screen as tests run.
"""

import asyncio
import uuid
import logging
from datetime import datetime
from enum import Enum
from dataclasses import dataclass, field
from typing import Dict, List, Optional

from app.database import async_session
from app.services.browser_manager import browser_manager
from app.services.test_executor import execute_test_case

logger = logging.getLogger(__name__)


class TCStatus(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    PASSED = "passed"
    FAILED = "failed"
    SKIPPED = "skipped"


@dataclass
class TestCaseState:
    tc_id: str
    title: str
    description: str
    status: TCStatus = TCStatus.PENDING
    error_message: Optional[str] = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None


@dataclass
class ExecutionState:
    execution_id: str
    target_id: str
    base_url: str
    target_name: str
    run_id: str
    test_cases: List[TestCaseState] = field(default_factory=list)
    current_index: int = -1
    status: str = "running"  # running, paused, completed, error
    is_paused: bool = False
    _pause_event: Optional[asyncio.Event] = field(default=None, repr=False)

    @property
    def total(self) -> int:
        return len(self.test_cases)

    @property
    def passed(self) -> int:
        return sum(1 for tc in self.test_cases if tc.status == TCStatus.PASSED)

    @property
    def failed_count(self) -> int:
        return sum(1 for tc in self.test_cases if tc.status == TCStatus.FAILED)

    @property
    def completed_count(self) -> int:
        return sum(1 for tc in self.test_cases if tc.status in (TCStatus.PASSED, TCStatus.FAILED, TCStatus.SKIPPED))

    @property
    def progress_pct(self) -> int:
        if self.total == 0:
            return 0
        return int(self.completed_count / self.total * 100)

    @property
    def failed_queue(self) -> List[TestCaseState]:
        return [tc for tc in self.test_cases if tc.status == TCStatus.FAILED]

    @property
    def current_test_name(self) -> Optional[str]:
        if 0 <= self.current_index < self.total:
            return self.test_cases[self.current_index].title
        return None


# In-memory store
_executions: Dict[str, ExecutionState] = {}


async def start_execution(target_id: str) -> ExecutionState:
    """Load test cases from DB, launch headed browser, start running."""
    from sqlalchemy import select
    from app.models.automation import TestTarget, AutomationTestCase

    async with async_session() as session:
        result = await session.execute(
            select(TestTarget).where(TestTarget.id == target_id)
        )
        target = result.scalar_one_or_none()
        if not target:
            raise ValueError(f"Target {target_id} not found")

        result = await session.execute(
            select(AutomationTestCase)
            .where(AutomationTestCase.target_id == target_id)
            .where(AutomationTestCase.is_active == True)
        )
        db_cases = result.scalars().all()
        if not db_cases:
            raise ValueError(f"No test cases found for target {target_id}")

    # Clean up any previous sessions
    await browser_manager.cleanup_all()

    execution_id = str(uuid.uuid4())
    run_id = execution_id

    # Launch headed browser — visible on screen
    await browser_manager.create_session(run_id)

    tc_states = [
        TestCaseState(
            tc_id=str(tc.id),
            title=tc.title,
            description=tc.description,
        )
        for tc in db_cases
    ]

    pause_event = asyncio.Event()
    pause_event.set()

    state = ExecutionState(
        execution_id=execution_id,
        target_id=target_id,
        base_url=str(target.base_url),
        target_name=str(target.name),
        run_id=run_id,
        test_cases=tc_states,
        _pause_event=pause_event,
    )

    _executions[execution_id] = state

    # Start background execution
    asyncio.create_task(_run_loop(execution_id))

    return state


async def _run_loop(execution_id: str):
    """Run test cases sequentially."""
    state = _executions.get(execution_id)
    if not state:
        return

    try:
        for i, tc in enumerate(state.test_cases):
            # Wait if paused
            if state._pause_event and not state._pause_event.is_set():
                state.status = "paused"
                await state._pause_event.wait()
                state.status = "running"

            if tc.status in (TCStatus.PASSED, TCStatus.SKIPPED):
                continue

            state.current_index = i
            await _execute_single_test(state, i)

        state.status = "completed"
        state.current_index = -1
        logger.info(f"Execution {execution_id} completed: {state.passed}/{state.total} passed")

    except Exception as e:
        logger.exception(f"Execution {execution_id} error")
        state.status = "error"

    finally:
        # Close browser when done
        try:
            await browser_manager.close_session(state.run_id)
        except Exception:
            pass


async def _execute_single_test(state: ExecutionState, index: int):
    """Execute a single test case against the target."""
    tc = state.test_cases[index]
    tc.status = TCStatus.RUNNING
    tc.started_at = datetime.utcnow()
    tc.error_message = None

    try:
        session = browser_manager.get_session(state.run_id)
        if not session or not session.page:
            tc.status = TCStatus.FAILED
            tc.error_message = "Browser session lost"
            return

        page = session.page
        if page.is_closed():
            tc.status = TCStatus.FAILED
            tc.error_message = "Browser page is closed"
            return

        # Clear cookies between tests
        try:
            await page.context.clear_cookies()
        except Exception:
            pass

        # Run the real test actions
        logger.info(f"Executing TC #{index+1}: {tc.title}")
        passed, error_msg = await execute_test_case(
            page=page,
            base_url=state.base_url,
            title=tc.title,
            description=tc.description,
        )

        if passed:
            tc.status = TCStatus.PASSED
            tc.completed_at = datetime.utcnow()
            logger.info(f"TC #{index+1} {tc.title}: PASSED")
        else:
            tc.status = TCStatus.FAILED
            tc.error_message = error_msg
            tc.completed_at = datetime.utcnow()
            logger.warning(f"TC #{index+1} {tc.title}: FAILED - {error_msg}")

    except Exception as e:
        tc.status = TCStatus.FAILED
        tc.error_message = str(e)
        tc.completed_at = datetime.utcnow()
        logger.warning(f"TC #{index+1} {tc.title}: FAILED - {e}")


def get_execution(execution_id: str) -> Optional[ExecutionState]:
    return _executions.get(execution_id)


def get_execution_status(execution_id: str) -> Optional[dict]:
    state = _executions.get(execution_id)
    if not state:
        return None

    return {
        "execution_id": state.execution_id,
        "target_name": state.target_name,
        "base_url": state.base_url,
        "status": state.status,
        "current_index": state.current_index,
        "total": state.total,
        "passed": state.passed,
        "failed": state.failed_count,
        "completed": state.completed_count,
        "progress_pct": state.progress_pct,
        "current_test_name": state.current_test_name,
        "test_cases": [
            {
                "tc_id": tc.tc_id,
                "title": tc.title,
                "status": tc.status.value,
                "error_message": tc.error_message,
            }
            for tc in state.test_cases
        ],
        "failed_queue": [
            {
                "tc_id": tc.tc_id,
                "title": tc.title,
                "error_message": tc.error_message,
            }
            for tc in state.failed_queue
        ],
    }


async def take_control(execution_id: str) -> bool:
    state = _executions.get(execution_id)
    if not state or not state._pause_event:
        return False
    state.is_paused = True
    state._pause_event.clear()
    state.status = "paused"
    logger.info(f"Execution {execution_id}: paused")
    return True


async def release_control(execution_id: str) -> bool:
    state = _executions.get(execution_id)
    if not state or not state._pause_event:
        return False
    state.is_paused = False
    state._pause_event.set()
    state.status = "running"
    logger.info(f"Execution {execution_id}: resumed")
    return True


async def rerun_test(execution_id: str, tc_id: str) -> Optional[dict]:
    state = _executions.get(execution_id)
    if not state:
        return None

    tc_index = None
    for i, tc in enumerate(state.test_cases):
        if tc.tc_id == tc_id:
            tc_index = i
            break

    if tc_index is None:
        return None

    state.current_index = tc_index
    await _execute_single_test(state, tc_index)

    tc = state.test_cases[tc_index]
    return {
        "tc_id": tc.tc_id,
        "title": tc.title,
        "status": tc.status.value,
        "error_message": tc.error_message,
    }


async def set_verdict(execution_id: str, tc_id: str, verdict: str) -> Optional[dict]:
    state = _executions.get(execution_id)
    if not state:
        return None

    for tc in state.test_cases:
        if tc.tc_id == tc_id:
            if verdict == "pass":
                tc.status = TCStatus.PASSED
            elif verdict == "fail":
                tc.status = TCStatus.FAILED
            elif verdict == "skip":
                tc.status = TCStatus.SKIPPED
            tc.completed_at = datetime.utcnow()
            return {
                "tc_id": tc.tc_id,
                "title": tc.title,
                "status": tc.status.value,
            }

    return None
