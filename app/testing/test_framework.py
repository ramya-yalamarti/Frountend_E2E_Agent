"""
Async Test Framework - TestCase, TestRunner, UIAssertions for frontend tests.
Adapted from frontend-testing-agent for async Playwright + INT-AUTO browser_manager.
"""

import time
from pathlib import Path
from datetime import datetime
from dataclasses import dataclass, field
from typing import List, Optional
from enum import Enum

from playwright.async_api import Page, expect
from rich.console import Console
from rich.table import Table

console = Console()


class TestStatus(Enum):
    PASSED = "passed"
    FAILED = "failed"
    SKIPPED = "skipped"
    ERROR = "error"


@dataclass
class TestResult:
    name: str
    suite: str
    status: TestStatus
    duration_ms: float
    error_message: str = ""
    screenshot_path: str = ""
    steps: List[str] = field(default_factory=list)


@dataclass
class SuiteResult:
    name: str
    results: List[TestResult] = field(default_factory=list)
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None

    @property
    def passed(self) -> int:
        return sum(1 for r in self.results if r.status == TestStatus.PASSED)

    @property
    def failed(self) -> int:
        return sum(1 for r in self.results if r.status == TestStatus.FAILED)

    @property
    def errors(self) -> int:
        return sum(1 for r in self.results if r.status == TestStatus.ERROR)

    @property
    def skipped(self) -> int:
        return sum(1 for r in self.results if r.status == TestStatus.SKIPPED)

    @property
    def total(self) -> int:
        return len(self.results)

    @property
    def duration_ms(self) -> float:
        return sum(r.duration_ms for r in self.results)


class UIAssertions:
    """Async assertion helpers for UI testing."""

    def __init__(self, page: Page):
        self.page = page

    async def element_visible(self, selector: str, message: str = ""):
        loc = self.page.locator(selector)
        try:
            await expect(loc.first).to_be_visible(timeout=10000)
        except Exception:
            msg = message or f"Element '{selector}' is not visible"
            raise AssertionError(msg)

    async def element_hidden(self, selector: str, message: str = ""):
        loc = self.page.locator(selector)
        try:
            await expect(loc.first).to_be_hidden(timeout=5000)
        except Exception:
            msg = message or f"Element '{selector}' should be hidden but is visible"
            raise AssertionError(msg)

    async def element_contains_text(self, selector: str, expected_text: str, message: str = ""):
        loc = self.page.locator(selector)
        try:
            await expect(loc.first).to_contain_text(expected_text, timeout=10000)
        except Exception:
            actual = await loc.first.text_content() or ""
            msg = message or (
                f"Element '{selector}' expected to contain '{expected_text}', "
                f"got '{actual[:100]}'"
            )
            raise AssertionError(msg)

    async def element_has_value(self, selector: str, expected_value: str, message: str = ""):
        loc = self.page.locator(selector)
        try:
            await expect(loc.first).to_have_value(expected_value, timeout=5000)
        except Exception:
            msg = message or f"Element '{selector}' expected value '{expected_value}'"
            raise AssertionError(msg)

    async def page_title_contains(self, expected: str, message: str = ""):
        title = await self.page.title()
        if expected.lower() not in title.lower():
            msg = message or f"Page title expected to contain '{expected}', got '{title}'"
            raise AssertionError(msg)

    async def url_contains(self, expected: str, message: str = ""):
        url = self.page.url
        if expected not in url:
            msg = message or f"URL expected to contain '{expected}', got '{url}'"
            raise AssertionError(msg)

    async def url_equals(self, expected: str, message: str = ""):
        url = self.page.url
        if url.rstrip("/") != expected.rstrip("/"):
            msg = message or f"URL expected '{expected}', got '{url}'"
            raise AssertionError(msg)

    async def element_count(self, selector: str, expected_count: int, message: str = ""):
        count = await self.page.locator(selector).count()
        if count != expected_count:
            msg = message or (
                f"Expected {expected_count} elements for '{selector}', found {count}"
            )
            raise AssertionError(msg)

    async def element_count_gte(self, selector: str, min_count: int, message: str = ""):
        count = await self.page.locator(selector).count()
        if count < min_count:
            msg = message or (
                f"Expected at least {min_count} elements for '{selector}', found {count}"
            )
            raise AssertionError(msg)

    async def element_has_attribute(
        self, selector: str, attribute: str, value: Optional[str] = None, message: str = ""
    ):
        loc = self.page.locator(selector).first
        attr_val = await loc.get_attribute(attribute)
        if attr_val is None:
            msg = message or f"Element '{selector}' missing attribute '{attribute}'"
            raise AssertionError(msg)
        if value is not None and attr_val != value:
            msg = message or (
                f"Element '{selector}' attribute '{attribute}' "
                f"expected '{value}', got '{attr_val}'"
            )
            raise AssertionError(msg)


class TestCase:
    """Async base class for frontend test cases."""

    def __init__(
        self,
        page: Page,
        base_url: str,
        screenshot_dir: str = "screenshots",
        browser_manager=None,
        capture_screenshot_fn=None,
    ):
        self.page = page
        self.base_url = base_url.rstrip("/")
        self.screenshot_dir = Path(screenshot_dir)
        self.screenshot_dir.mkdir(parents=True, exist_ok=True)
        self.assertions = UIAssertions(page)
        self._steps: List[str] = []
        self._browser_manager = browser_manager
        self._capture_screenshot_fn = capture_screenshot_fn

    def step(self, description: str):
        self._steps.append(description)
        console.print(f"    [dim]Step: {description}[/dim]")

    async def navigate(self, path: str = "/"):
        url = f"{self.base_url}{path}" if path.startswith("/") else path
        self.step(f"Navigate to {url}")
        await self.page.goto(url, wait_until="domcontentloaded")
        await self._push_live_frame()

    async def click(self, selector: str, description: str = ""):
        self.step(description or f"Click '{selector}'")
        await self.page.locator(selector).first.click()
        await self._push_live_frame()

    async def fill(self, selector: str, value: str, description: str = ""):
        self.step(description or f"Fill '{selector}' with '{value}'")
        await self.page.locator(selector).first.fill(value)
        await self._push_live_frame()

    async def wait(self, ms: int = 1000):
        await self.page.wait_for_timeout(ms)
        await self._push_live_frame()

    async def wait_for(self, selector: str, state: str = "visible", timeout: int = 10000):
        self.step(f"Wait for '{selector}' to be {state}")
        await self.page.locator(selector).first.wait_for(state=state, timeout=timeout)
        await self._push_live_frame()

    async def get_text(self, selector: str) -> str:
        return await self.page.locator(selector).first.text_content() or ""

    async def _push_live_frame(self):
        if self._capture_screenshot_fn:
            await self._capture_screenshot_fn()

    async def take_screenshot(self, name: str) -> str:
        filename = f"{name}_{int(time.time())}.png"
        path = str(self.screenshot_dir / filename)
        await self.page.screenshot(path=path, full_page=False)
        return path

    async def setup(self):
        pass

    async def teardown(self):
        pass


class TestRunner:
    """Async test runner - discovers and executes test methods."""

    def __init__(
        self,
        page: Page,
        base_url: str,
        screenshot_dir: str = "screenshots",
        screenshot_on_failure: bool = True,
        retry_count: int = 0,
        capture_screenshot_fn=None,
    ):
        self.page = page
        self.base_url = base_url
        self.screenshot_dir = screenshot_dir
        self.screenshot_on_failure = screenshot_on_failure
        self.retry_count = retry_count
        self.capture_screenshot_fn = capture_screenshot_fn
        self.suite_results: List[SuiteResult] = []

    async def run_suite(self, suite_class: type) -> SuiteResult:
        suite_name = suite_class.__name__
        suite_result = SuiteResult(name=suite_name, start_time=datetime.now())

        test_methods = sorted([m for m in dir(suite_class) if m.startswith("test_")])

        console.print(f"\n[bold cyan]Suite: {suite_name}[/bold cyan] ({len(test_methods)} tests)")
        console.print("-" * 60)

        for method_name in test_methods:
            result = await self._run_single_test(suite_class, method_name)
            suite_result.results.append(result)

            icon = {
                TestStatus.PASSED: "[green]PASS[/green]",
                TestStatus.FAILED: "[red]FAIL[/red]",
                TestStatus.ERROR: "[red]ERROR[/red]",
                TestStatus.SKIPPED: "[yellow]SKIP[/yellow]",
            }[result.status]
            console.print(f"  {icon}  {method_name} ({result.duration_ms:.0f}ms)")
            if result.error_message:
                console.print(f"         [red]{result.error_message}[/red]")
            if result.screenshot_path:
                console.print(f"         [dim]Screenshot: {result.screenshot_path}[/dim]")

        suite_result.end_time = datetime.now()
        self.suite_results.append(suite_result)
        return suite_result

    async def _run_single_test(self, suite_class: type, method_name: str) -> TestResult:
        best_result = None
        for attempt in range(1 + self.retry_count):
            result = await self._execute_test(suite_class, method_name, attempt)
            best_result = result
            if result.status == TestStatus.PASSED:
                break
            if attempt < self.retry_count:
                console.print(f"    [yellow]Retrying ({attempt + 1}/{self.retry_count})...[/yellow]")
        return best_result

    async def _execute_test(
        self, suite_class: type, method_name: str, attempt: int
    ) -> TestResult:
        start = time.time()
        instance = suite_class(
            page=self.page,
            base_url=self.base_url,
            screenshot_dir=self.screenshot_dir,
            capture_screenshot_fn=self.capture_screenshot_fn,
        )

        try:
            await instance.setup()
            method = getattr(instance, method_name)
            await method()
            duration = (time.time() - start) * 1000
            return TestResult(
                name=method_name,
                suite=suite_class.__name__,
                status=TestStatus.PASSED,
                duration_ms=duration,
                steps=instance._steps,
            )
        except AssertionError as e:
            duration = (time.time() - start) * 1000
            screenshot_path = ""
            if self.screenshot_on_failure:
                try:
                    screenshot_path = await instance.take_screenshot(
                        f"{suite_class.__name__}_{method_name}_fail"
                    )
                except Exception:
                    pass
            return TestResult(
                name=method_name,
                suite=suite_class.__name__,
                status=TestStatus.FAILED,
                duration_ms=duration,
                error_message=str(e),
                screenshot_path=screenshot_path,
                steps=instance._steps,
            )
        except Exception as e:
            duration = (time.time() - start) * 1000
            screenshot_path = ""
            if self.screenshot_on_failure:
                try:
                    screenshot_path = await instance.take_screenshot(
                        f"{suite_class.__name__}_{method_name}_error"
                    )
                except Exception:
                    pass
            return TestResult(
                name=method_name,
                suite=suite_class.__name__,
                status=TestStatus.ERROR,
                duration_ms=duration,
                error_message=f"{type(e).__name__}: {e}",
                screenshot_path=screenshot_path,
                steps=instance._steps,
            )
        finally:
            try:
                await instance.teardown()
            except Exception:
                pass

    def print_summary(self):
        table = Table(title="Test Results Summary", show_lines=True)
        table.add_column("Suite", style="bold")
        table.add_column("Passed", style="green", justify="center")
        table.add_column("Failed", style="red", justify="center")
        table.add_column("Errors", style="red", justify="center")
        table.add_column("Skipped", style="yellow", justify="center")
        table.add_column("Duration", justify="right")

        total_passed = total_failed = total_errors = total_skipped = 0
        total_duration = 0.0

        for suite in self.suite_results:
            table.add_row(
                suite.name,
                str(suite.passed),
                str(suite.failed),
                str(suite.errors),
                str(suite.skipped),
                f"{suite.duration_ms:.0f}ms",
            )
            total_passed += suite.passed
            total_failed += suite.failed
            total_errors += suite.errors
            total_skipped += suite.skipped
            total_duration += suite.duration_ms

        table.add_row(
            "[bold]TOTAL[/bold]",
            f"[bold]{total_passed}[/bold]",
            f"[bold]{total_failed}[/bold]",
            f"[bold]{total_errors}[/bold]",
            f"[bold]{total_skipped}[/bold]",
            f"[bold]{total_duration:.0f}ms[/bold]",
        )
        console.print("\n")
        console.print(table)

        total = total_passed + total_failed + total_errors + total_skipped
        if total_failed == 0 and total_errors == 0:
            console.print(f"\n[bold green]ALL {total_passed} TESTS PASSED[/bold green]")
        else:
            console.print(
                f"\n[bold red]{total_failed + total_errors} TEST(S) FAILED out of {total}[/bold red]"
            )

    def get_all_results(self) -> List[TestResult]:
        return [r for suite in self.suite_results for r in suite.results]
