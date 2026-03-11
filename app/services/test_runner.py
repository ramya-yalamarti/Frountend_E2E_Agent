"""
Test Runner Service - Orchestrates test execution with browser_manager.

One browser per run, new context per test. Runs the-internet suites.
"""

import uuid
from pathlib import Path
from typing import List, Optional

from rich.console import Console
from rich.panel import Panel

from app.config import settings
from app.services.browser_manager import browser_manager
from app.testing.test_framework import TestRunner, TestStatus
from app.testing.report_generator import generate_html_report

# the-internet test suites
from app.testing.tests.test_login import LoginTests
from app.testing.tests.test_navigation import NavigationTests
from app.testing.tests.test_forms import FormTests
from app.testing.tests.test_dynamic_content import DynamicContentTests

console = Console()

SUITES = {
    "login": LoginTests,
    "navigation": NavigationTests,
    "forms": FormTests,
    "dynamic": DynamicContentTests,
}


async def run_tests(
    target_url: Optional[str] = None,
    suite_names: Optional[List[str]] = None,
    use_local: bool = True,
    generate_report: bool = True,
    run_id: Optional[str] = None,
) -> dict:
    """
    Run frontend tests against target_url.
    Returns run_id, results summary, report_path.
    """
    target_url = target_url or settings.TARGET_URL
    suite_names = suite_names or list(SUITES.keys())

    run_id = run_id or str(uuid.uuid4())
    screenshot_dir = str(Path(__file__).parent.parent.parent / settings.SCREENSHOT_DIR)
    report_dir = str(Path(__file__).parent.parent.parent / settings.REPORT_DIR)

    console.print(Panel(
        f"[bold cyan]INT-AUTO Test Run[/bold cyan]\n\n"
        f"Run ID:  {run_id[:8]}...\n"
        f"Target:  {target_url}\n"
        f"Suites:  {', '.join(suite_names)}\n"
        f"Mode:    {'local' if use_local else 'AgentCore'}",
        title="the-internet.herokuapp.com",
        border_style="cyan",
    ))

    # Use existing session if already created (by /api/runs/start), otherwise create one
    session = browser_manager.get_session(run_id)
    if not session:
        session = await browser_manager.create_session(run_id, use_local=use_local)
    page = session.page

    async def capture_for_live_view():
        await browser_manager.capture_screenshot(run_id)

    runner = TestRunner(
        page=page,
        base_url=target_url,
        screenshot_dir=screenshot_dir,
        screenshot_on_failure=True,
        retry_count=settings.RETRY_COUNT,
        capture_screenshot_fn=capture_for_live_view,
    )

    # Run each suite - first test uses initial page, subsequent tests get new context
    suites_to_run = [SUITES[name] for name in suite_names if name in SUITES]
    for i, suite_class in enumerate(suites_to_run):
        if i > 0:
            page = await browser_manager.new_context_for_test(run_id)
            runner.page = page
        await runner.run_suite(suite_class)

    runner.print_summary()

    # Generate report
    report_path = ""
    report_url = ""
    if generate_report:
        report_path = generate_html_report(
            suite_results=runner.suite_results,
            output_dir=report_dir,
            target_url=target_url,
        )
        # URL for frontend to open report
        from os.path import basename
        report_url = f"/api/reports/{basename(report_path)}"
        console.print(f"\n[cyan]Report:[/cyan] {report_path}")

    # Close session
    await browser_manager.close_session(run_id)

    all_results = runner.get_all_results()
    passed = sum(1 for r in all_results if r.status == TestStatus.PASSED)
    failed = sum(1 for r in all_results if r.status in (TestStatus.FAILED, TestStatus.ERROR))
    total = len(all_results)

    return {
        "run_id": run_id,
        "target_url": target_url,
        "total": total,
        "passed": passed,
        "failed": failed,
        "report_path": report_path,
        "report_url": report_url,
        "suite_results": [
            {
                "name": s.name,
                "passed": s.passed,
                "failed": s.failed,
                "errors": s.errors,
                "total": s.total,
            }
            for s in runner.suite_results
        ],
    }
