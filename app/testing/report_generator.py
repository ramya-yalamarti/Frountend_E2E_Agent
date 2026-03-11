"""HTML report generator for test results."""

import os
from pathlib import Path
from datetime import datetime
from typing import List

from app.testing.test_framework import SuiteResult, TestResult, TestStatus


def generate_html_report(
    suite_results: List[SuiteResult],
    output_dir: str = "reports",
    target_url: str = "",
) -> str:
    """Generate an HTML report from test results and return the file path."""
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    report_file = output_path / f"test_report_{timestamp}.html"

    all_results = []
    for suite in suite_results:
        all_results.extend(suite.results)

    total = len(all_results)
    passed = sum(1 for r in all_results if r.status == TestStatus.PASSED)
    failed = sum(1 for r in all_results if r.status == TestStatus.FAILED)
    errors = sum(1 for r in all_results if r.status == TestStatus.ERROR)
    skipped = sum(1 for r in all_results if r.status == TestStatus.SKIPPED)
    total_duration = sum(r.duration_ms for r in all_results)
    pass_rate = (passed / total * 100) if total > 0 else 0

    suite_rows = ""
    for suite in suite_results:
        for result in suite.results:
            status_class = {
                TestStatus.PASSED: "passed",
                TestStatus.FAILED: "failed",
                TestStatus.ERROR: "error",
                TestStatus.SKIPPED: "skipped",
            }[result.status]
            status_label = result.status.value.upper()

            steps_html = ""
            if result.steps:
                steps_list = "".join(f"<li>{s}</li>" for s in result.steps)
                steps_html = f'<ul class="steps">{steps_list}</ul>'

            error_html = ""
            if result.error_message:
                error_html = f'<div class="error-msg">{result.error_message}</div>'

            screenshot_html = ""
            if result.screenshot_path:
                rel_path = os.path.relpath(result.screenshot_path, str(output_path))
                screenshot_html = (
                    f'<div class="screenshot">'
                    f'<a href="{rel_path}" target="_blank">View Screenshot</a>'
                    f'</div>'
                )

            suite_rows += f"""
            <tr class="{status_class}">
                <td>{result.suite}</td>
                <td>{result.name}</td>
                <td><span class="badge {status_class}">{status_label}</span></td>
                <td>{result.duration_ms:.0f}ms</td>
                <td>{error_html}{steps_html}{screenshot_html}</td>
            </tr>"""

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>INT-AUTO Test Report - {datetime.now().strftime("%Y-%m-%d %H:%M")}</title>
    <style>
        * {{ box-sizing: border-box; margin: 0; padding: 0; }}
        body {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; background: #f5f5f5; color: #333; }}
        .header {{ background: #232f3e; color: white; padding: 20px 30px; }}
        .header h1 {{ font-size: 22px; font-weight: 400; }}
        .header .subtitle {{ font-size: 13px; opacity: 0.7; margin-top: 4px; }}
        .summary {{ display: flex; gap: 16px; padding: 20px 30px; background: white; border-bottom: 1px solid #e0e0e0; flex-wrap: wrap; }}
        .summary-card {{ padding: 16px 24px; border-radius: 8px; text-align: center; min-width: 120px; }}
        .summary-card .number {{ font-size: 32px; font-weight: 700; }}
        .summary-card .label {{ font-size: 12px; text-transform: uppercase; letter-spacing: 1px; margin-top: 4px; opacity: 0.7; }}
        .card-total {{ background: #e8f4fd; color: #0073bb; }}
        .card-passed {{ background: #e6f9e6; color: #28a745; }}
        .card-failed {{ background: #fde8e8; color: #dc3545; }}
        .card-rate {{ background: #fff3cd; color: #856404; }}
        .card-time {{ background: #f0f0f0; color: #555; }}
        .content {{ padding: 20px 30px; }}
        table {{ width: 100%; border-collapse: collapse; background: white; border-radius: 8px; overflow: hidden; box-shadow: 0 1px 3px rgba(0,0,0,0.1); }}
        th {{ background: #f8f9fa; padding: 12px 16px; text-align: left; font-weight: 600; font-size: 13px; border-bottom: 2px solid #dee2e6; }}
        td {{ padding: 10px 16px; border-bottom: 1px solid #f0f0f0; font-size: 14px; vertical-align: top; }}
        tr.passed td:first-child {{ border-left: 3px solid #28a745; }}
        tr.failed td:first-child {{ border-left: 3px solid #dc3545; }}
        tr.error td:first-child {{ border-left: 3px solid #dc3545; }}
        tr.skipped td:first-child {{ border-left: 3px solid #ffc107; }}
        .badge {{ padding: 3px 10px; border-radius: 12px; font-size: 11px; font-weight: 600; text-transform: uppercase; }}
        .badge.passed {{ background: #d4edda; color: #155724; }}
        .badge.failed {{ background: #f8d7da; color: #721c24; }}
        .badge.error {{ background: #f8d7da; color: #721c24; }}
        .badge.skipped {{ background: #fff3cd; color: #856404; }}
        .error-msg {{ color: #dc3545; font-size: 13px; margin: 4px 0; font-family: monospace; background: #fff5f5; padding: 6px 10px; border-radius: 4px; }}
        .steps {{ font-size: 12px; color: #666; margin-top: 6px; padding-left: 18px; }}
        .steps li {{ margin: 2px 0; }}
        .screenshot a {{ font-size: 12px; color: #0073bb; }}
        .footer {{ text-align: center; padding: 20px; color: #999; font-size: 12px; }}
    </style>
</head>
<body>
    <div class="header">
        <h1>INT-AUTO Frontend Test Report</h1>
        <div class="subtitle">
            Target: {target_url} | Generated: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")} | the-internet.herokuapp.com
        </div>
    </div>

    <div class="summary">
        <div class="summary-card card-total">
            <div class="number">{total}</div>
            <div class="label">Total Tests</div>
        </div>
        <div class="summary-card card-passed">
            <div class="number">{passed}</div>
            <div class="label">Passed</div>
        </div>
        <div class="summary-card card-failed">
            <div class="number">{failed + errors}</div>
            <div class="label">Failed</div>
        </div>
        <div class="summary-card card-rate">
            <div class="number">{pass_rate:.0f}%</div>
            <div class="label">Pass Rate</div>
        </div>
        <div class="summary-card card-time">
            <div class="number">{total_duration / 1000:.1f}s</div>
            <div class="label">Duration</div>
        </div>
    </div>

    <div class="content">
        <table>
            <thead>
                <tr>
                    <th>Suite</th>
                    <th>Test</th>
                    <th>Status</th>
                    <th>Duration</th>
                    <th>Details</th>
                </tr>
            </thead>
            <tbody>
                {suite_rows}
            </tbody>
        </table>
    </div>

    <div class="footer">
        INT-AUTO | the-internet.herokuapp.com
    </div>
</body>
</html>"""

    with open(report_file, "w") as f:
        f.write(html)

    return str(report_file)
