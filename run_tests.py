#!/usr/bin/env python3
"""
CLI to run the-internet.herokuapp.com tests.

Usage:
    python run_tests.py                    # all suites, local browser
    python run_tests.py --suite login      # single suite
    python run_tests.py --suite login navigation
    python run_tests.py --url https://the-internet.herokuapp.com
    python run_tests.py --agentcore        # use AgentCore cloud browser
"""
import asyncio
import argparse
import sys

from app.config import settings
from app.services.test_runner import run_tests

SUITES = ["login", "navigation", "forms", "dynamic"]


def main():
    parser = argparse.ArgumentParser(description="INT-AUTO - Run frontend tests")
    parser.add_argument("--url", default=None, help=f"Target URL (default: {settings.TARGET_URL})")
    parser.add_argument(
        "--suite",
        nargs="+",
        choices=SUITES + ["all"],
        default=["all"],
        help="Suite(s) to run",
    )
    parser.add_argument(
        "--agentcore",
        action="store_true",
        help="Use AgentCore cloud browser (default: local)",
    )
    args = parser.parse_args()

    suite_names = SUITES if "all" in args.suite else args.suite

    result = asyncio.run(
        run_tests(
            target_url=args.url,
            suite_names=suite_names,
            use_local=not args.agentcore,
            generate_report=True,
        )
    )

    exit_code = 0 if result["failed"] == 0 else 1
    sys.exit(exit_code)


if __name__ == "__main__":
    main()
