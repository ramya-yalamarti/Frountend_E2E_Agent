"""
INT-AUTO FastAPI Application

Live view opens in a NEW BROWSER TAB (like frontend-testing-agent).
Never embed DCV in iframe/div - it fails. Open a dedicated tab instead.
"""

import asyncio
import logging
import traceback
import uuid
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Dict, Any, Optional

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, FileResponse, JSONResponse
from pydantic import BaseModel

from app.config import settings
from app.database import init_db, async_session
from app.models.automation import TestTarget, AutomationTestCase
from app.routers import live_view, execution, dashboard
from app.services.browser_manager import browser_manager
from app.services.test_runner import run_tests

logger = logging.getLogger(__name__)

# Track background test runs: run_id -> {status, result, error}
_run_tracker: Dict[str, Dict[str, Any]] = {}


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    logger.info("Database tables created/verified")
    yield
    await browser_manager.cleanup_all()


app = FastAPI(
    title="INT-AUTO",
    description="Frontend test automation with AgentCore and Playwright",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)




@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """Ensure all exceptions return useful detail (avoid empty 500)."""
    if isinstance(exc, HTTPException):
        return JSONResponse(status_code=exc.status_code, content={"detail": exc.detail})
    logger.exception("Unhandled exception")
    detail = str(exc) or repr(exc) or traceback.format_exc()
    return JSONResponse(status_code=500, content={"detail": detail})


app.include_router(dashboard.router)
app.include_router(live_view.router)
app.include_router(execution.router)


class ExecuteRequest(BaseModel):
    target_url: str | None = None
    suites: list[str] | None = None
    use_local: bool = True


@app.post("/api/runs/execute")
async def execute_tests(body: ExecuteRequest):
    """
    Synchronous: Run frontend tests and return results when done.
    """
    try:
        result = await run_tests(
            target_url=body.target_url,
            suite_names=body.suites,
            use_local=body.use_local,
            generate_report=True,
        )
        return result
    except asyncio.CancelledError:
        raise
    except Exception as e:
        logger.exception("Failed to run tests")
        detail = str(e) or repr(e) or traceback.format_exc()
        raise HTTPException(status_code=500, detail=detail)


@app.post("/api/runs/start")
async def start_tests(body: ExecuteRequest):
    """
    Async: Create browser session immediately, return run_id + live_view_url,
    then run tests in background. Poll /api/runs/{run_id}/status for results.
    Like manager's reference: browser starts -> live view opens -> tests run while you watch.
    """
    try:
        run_id = str(uuid.uuid4())

        # Create browser session NOW (so DCV live view is available immediately)
        session = await browser_manager.create_session(run_id, use_local=body.use_local)

        # Track this run
        _run_tracker[run_id] = {
            "status": "running",
            "result": None,
            "error": None,
        }

        # Build the live view URL
        live_view_url = f"/api/runs/{run_id}/live-view"

        # Run tests in background
        async def _run_in_background():
            try:
                result = await run_tests(
                    target_url=body.target_url,
                    suite_names=body.suites,
                    use_local=body.use_local,
                    generate_report=True,
                    run_id=run_id,
                )
                _run_tracker[run_id]["status"] = "completed"
                _run_tracker[run_id]["result"] = result
            except Exception as e:
                logger.exception(f"Background test run {run_id} failed")
                _run_tracker[run_id]["status"] = "error"
                _run_tracker[run_id]["error"] = str(e) or repr(e)

        asyncio.create_task(_run_in_background())

        return {
            "run_id": run_id,
            "live_view_url": live_view_url,
            "status": "running",
            "message": "Tests started. Open live_view_url to watch. Poll /api/runs/{run_id}/status for results.",
        }
    except asyncio.CancelledError:
        raise
    except Exception as e:
        logger.exception("Failed to start tests")
        detail = str(e) or repr(e) or traceback.format_exc()
        raise HTTPException(status_code=500, detail=detail)


@app.get("/api/runs/{run_id}/status")
async def get_run_status(run_id: str):
    """Poll this to check if a background test run has completed."""
    tracker = _run_tracker.get(run_id)
    if not tracker:
        raise HTTPException(status_code=404, detail="Run not found")

    response: Dict[str, Any] = {"run_id": run_id, "status": tracker["status"]}
    if tracker["status"] == "completed" and tracker["result"]:
        response.update(tracker["result"])
    elif tracker["status"] == "error":
        response["error"] = tracker["error"]

    return response


@app.get("/api/reports/{filename}")
async def get_report(filename: str):
    """Serve HTML test report so frontend can open it."""
    report_dir = Path(__file__).parent.parent / settings.REPORT_DIR
    path = report_dir / filename
    if not path.exists() or not path.is_file():
        raise HTTPException(status_code=404, detail="Report not found")
    if ".." in filename or not filename.endswith(".html"):
        raise HTTPException(status_code=400, detail="Invalid filename")
    return FileResponse(path, media_type="text/html")


@app.get("/api/sessions")
async def list_sessions():
    """Active browser sessions - for dashboard to show View Live buttons."""
    return browser_manager.list_sessions()


# --- Simple dashboard: "Open Live View in New Tab" ---

DASHBOARD_HTML = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>INT-AUTO Live View</title>
  <style>
    * { margin: 0; padding: 0; box-sizing: border-box; }
    body {
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
      background: #1a1a2e;
      color: #fff;
      min-height: 100vh;
      display: flex;
      flex-direction: column;
      align-items: center;
      justify-content: center;
      padding: 24px;
    }
    .card {
      background: #232f3e;
      border-radius: 12px;
      padding: 32px;
      max-width: 480px;
      width: 100%;
      text-align: center;
    }
    h1 { font-size: 24px; font-weight: 500; margin-bottom: 8px; }
    .subtitle { font-size: 14px; opacity: 0.7; margin-bottom: 24px; }
    .form { display: flex; flex-direction: column; gap: 16px; }
    input {
      padding: 12px 16px;
      border: 1px solid #3d4f5f;
      border-radius: 8px;
      background: #1a1a2e;
      color: #fff;
      font-size: 14px;
    }
    input::placeholder { color: #6b7c8d; }
    .btn {
      padding: 12px 24px;
      background: #00c853;
      color: #000;
      border: none;
      border-radius: 8px;
      font-size: 16px;
      font-weight: 600;
      cursor: pointer;
      transition: opacity 0.2s;
    }
    .btn:hover { opacity: 0.9; }
    .btn:disabled { opacity: 0.5; cursor: not-allowed; }
    .hint { font-size: 12px; opacity: 0.6; margin-top: 16px; }
    .active-list { margin-top: 24px; text-align: left; }
    .active-list h3 { font-size: 14px; margin-bottom: 12px; opacity: 0.8; }
    .run-item {
      display: flex;
      align-items: center;
      justify-content: space-between;
      padding: 10px 12px;
      background: #1a1a2e;
      border-radius: 8px;
      margin-bottom: 8px;
    }
    .run-id { font-family: monospace; font-size: 13px; }
  </style>
</head>
<body>
  <div class="card">
    <h1>INT-AUTO Live View</h1>
    <p class="subtitle">Open live browser session in a new tab (like frontend-testing-agent)</p>
    <form class="form" id="form">
      <input type="text" id="runId" placeholder="Run ID (e.g. abc12345-...)" />
      <button type="submit" class="btn" id="btn">Open Live View in New Tab</button>
    </form>
    <button type="button" class="btn" id="demoBtn" style="margin-top:12px;background:#ff9900;color:#000;width:100%;">
      Start Demo Session (local browser) → Open in New Tab
    </button>
    <p class="hint">Enter the run ID from an active test run, then click to open in a new browser tab.</p>
    <div class="active-list" id="activeList" style="display:none;">
      <h3>Active sessions</h3>
      <div id="runList"></div>
    </div>
  </div>
  <script>
    const apiBase = window.location.origin;
    const form = document.getElementById('form');
    const runIdInput = document.getElementById('runId');
    const btn = document.getElementById('btn');

    form.addEventListener('submit', (e) => {
      e.preventDefault();
      const runId = runIdInput.value.trim();
      if (!runId) return;
      const url = apiBase + '/api/runs/' + encodeURIComponent(runId) + '/live-view';
      window.open(url, '_blank', 'noopener,noreferrer');
    });

    const demoBtn = document.getElementById('demoBtn');
    demoBtn.addEventListener('click', async () => {
      demoBtn.disabled = true;
      try {
        const r = await fetch(apiBase + '/api/demo/session', { method: 'POST' });
        const data = await r.json();
        if (data.live_view_url) {
          window.open(apiBase + data.live_view_url, '_blank', 'noopener,noreferrer');
        }
      } catch (e) { console.error(e); }
      demoBtn.disabled = false;
    });

    // Fetch active sessions if API exists
    fetch(apiBase + '/api/sessions').then(r => r.ok ? r.json() : []).then(sessions => {
      if (sessions && sessions.length > 0) {
        document.getElementById('activeList').style.display = 'block';
        const list = document.getElementById('runList');
        list.innerHTML = sessions.map(s => `
          <div class="run-item">
            <span class="run-id">${s.run_id}</span>
            <button type="button" class="btn" style="padding:6px 12px;font-size:12px;"
              onclick="window.open('${apiBase}/api/runs/${encodeURIComponent(s.run_id)}/live-view', '_blank')">
              View Live
            </button>
          </div>
        `).join('');
      }
    }).catch(() => {});
  </script>
</body>
</html>"""


# Old dashboard removed — using app.routers.dashboard instead


@app.get("/health")
async def health():
    return {"status": "ok"}


# --- Demo: create a session to test live view (use_local=True for quick test) ---
@app.post("/api/demo/session")
async def create_demo_session():
    """
    Create a demo session for testing live view in new tab.
    Uses local browser - opens example.com. Good for verifying the flow.
    """
    # Debug: ensure we have a fallback for any exception with empty message
    try:
        import uuid
        run_id = str(uuid.uuid4())
        session = await browser_manager.create_session(run_id, use_local=True)
        page = session.page
        await page.goto("https://example.com", wait_until="domcontentloaded")
        await browser_manager.capture_screenshot(run_id)
        logger.info("create_demo_session success")
        return {
            "run_id": run_id,
            "live_view_url": f"/api/runs/{run_id}/live-view",
            "message": "Open live_view_url in new tab to see the session",
        }
    except asyncio.CancelledError:
        logger.warning("create_demo_session cancelled")
        raise
    except Exception as e:
        logger.exception("Failed to create demo session: %s", e)
        detail = str(e) or repr(e) or traceback.format_exc()
        raise HTTPException(status_code=500, detail=detail)


# --- Test Cases: seed + list ---

@app.post("/api/seed/krema")
async def seed_krema_test_cases():
    """Seed the Krema Nut Company target and 10 E2E test cases into DB."""
    from sqlalchemy import select

    async with async_session() as session:
        # Check if already seeded
        result = await session.execute(
            select(TestTarget).where(TestTarget.base_url == "https://krema.com")
        )
        existing = result.scalar_one_or_none()
        if existing:
            # Count test cases
            tc_result = await session.execute(
                select(AutomationTestCase).where(AutomationTestCase.target_id == existing.id)
            )
            count = len(tc_result.scalars().all())
            return {"message": f"Already seeded. Target: {existing.id}, test_cases: {count}"}

        # Create target
        target = TestTarget(
            name="Krema Nut Company",
            base_url="https://krema.com",
            description="E-commerce store selling nuts, nut butters, chocolates, and gift boxes. Shopify-based.",
        )
        session.add(target)
        await session.flush()  # get target.id

        test_cases = [
            {
                "title": "Add VIP 5 Pack Gift Boxes to Cart",
                "description": (
                    "Go to the home page. Navigate to the Gifts collection. "
                    "Find the '5 Pack Gift Packets' section. Locate the 'VIP 5 Pack Gift Box' ($58.99). "
                    "Add 2 units of the VIP 5 Pack Gift Box to the cart. "
                    "Verify the cart shows 2x VIP 5 Pack Gift Box with correct total."
                ),
                "preconditions": "User is on krema.com home page, cart is empty",
                "expected_results": "Cart contains 2x VIP 5 Pack Gift Box, subtotal is $117.98",
                "tags": ["e2e", "cart", "gifts"],
                "priority": "high",
            },
            {
                "title": "Search for Peanut Butter and View Product",
                "description": (
                    "Go to krema.com. Use the search functionality to search for 'peanut butter'. "
                    "Verify search results appear. Click on 'Natural Crunchy Peanut Butter 16 oz. Jar'. "
                    "Verify the product page loads with correct name, price ($4.99), and Add to Cart button."
                ),
                "preconditions": "User is on krema.com home page",
                "expected_results": "Product page shows Natural Crunchy Peanut Butter 16 oz. Jar at $4.99 with Add to Cart button visible",
                "tags": ["e2e", "search", "product"],
                "priority": "high",
            },
            {
                "title": "Add Chocolate Product to Cart and Update Quantity",
                "description": (
                    "Go to krema.com. Search for 'chocolate almonds'. "
                    "Click on 'Milk Chocolate Almonds 12 oz. Bag' ($7.99). "
                    "Add it to the cart. Go to the cart page. "
                    "Update the quantity to 3. Verify the line total updates to $23.97."
                ),
                "preconditions": "User is on krema.com, cart is empty",
                "expected_results": "Cart shows Milk Chocolate Almonds 12 oz. Bag, qty 3, line total $23.97",
                "tags": ["e2e", "cart", "quantity"],
                "priority": "high",
            },
            {
                "title": "Browse Gift Collection and Verify Products",
                "description": (
                    "Go to krema.com. Navigate to the Gifts collection via the main navigation menu. "
                    "Verify the gifts page loads with multiple gift box options visible. "
                    "Confirm at least 5 gift products are displayed including 2 Pack, 3 Pack, and 5 Pack options. "
                    "Verify each product shows a name, price, and image."
                ),
                "preconditions": "User is on krema.com home page",
                "expected_results": "Gifts collection page shows 5+ gift products with names, prices, and images",
                "tags": ["e2e", "navigation", "gifts"],
                "priority": "medium",
            },
            {
                "title": "Add Multiple Products and Verify Cart Total",
                "description": (
                    "Go to krema.com. Search for 'Giant Cashews Duo Gift Box' and add it to cart ($36.99). "
                    "Then search for 'Natural Creamy Peanut Butter 16 oz. Jar' and add it to cart ($4.99). "
                    "Go to the cart page. Verify both items appear in the cart. "
                    "Verify the subtotal is $41.98."
                ),
                "preconditions": "User is on krema.com, cart is empty",
                "expected_results": "Cart shows both products, subtotal is $41.98",
                "tags": ["e2e", "cart", "multi-product"],
                "priority": "high",
            },
            {
                "title": "Remove Item from Cart",
                "description": (
                    "Go to krema.com. Search for 'Dark Chocolate Cashew Crunch 6 oz. Bag' ($6.99) and add to cart. "
                    "Search for 'Milk Chocolate Malt Balls 8 oz. Bag' ($4.99) and add to cart. "
                    "Go to the cart. Verify 2 items in cart. "
                    "Remove the Dark Chocolate Cashew Crunch from the cart. "
                    "Verify only Milk Chocolate Malt Balls remains with subtotal $4.99."
                ),
                "preconditions": "User is on krema.com, cart is empty",
                "expected_results": "Cart shows only Milk Chocolate Malt Balls, subtotal $4.99",
                "tags": ["e2e", "cart", "remove"],
                "priority": "medium",
            },
            {
                "title": "Navigate Homepage Categories and Collections",
                "description": (
                    "Go to krema.com home page. Verify the page loads with the Krema Nut Company branding. "
                    "Check that the main navigation menu is visible with links to collections. "
                    "Click through to at least 3 different collection/category pages. "
                    "Verify each collection page loads with products displayed."
                ),
                "preconditions": "User is on krema.com home page",
                "expected_results": "Homepage loads with branding, navigation works, 3 collection pages load with products",
                "tags": ["e2e", "navigation", "smoke"],
                "priority": "medium",
            },
            {
                "title": "Product Page Details and Image Gallery",
                "description": (
                    "Go to krema.com. Navigate to the product 'Deluxe Snacker 5 Pack Gift Box' ($36.99). "
                    "Verify the product page shows: product title, price, description mentioning contents "
                    "(Colossal Pistachios, Milk Chocolate Peanuts, Sweet & Nutty Mix, Redskin Peanuts, Caramel Corn), "
                    "at least one product image, and an Add to Cart button."
                ),
                "preconditions": "User is on krema.com",
                "expected_results": "Product page shows all expected details: title, $36.99 price, contents description, image, and Add to Cart button",
                "tags": ["e2e", "product", "details"],
                "priority": "medium",
            },
            {
                "title": "Proceed to Checkout Flow",
                "description": (
                    "Go to krema.com. Search for 'Gourmet Mixed Nuts Duo Gift Box' ($26.99) and add to cart. "
                    "Go to the cart page. Click the checkout button. "
                    "Verify the checkout page loads with the order summary showing the product. "
                    "Verify shipping/contact information form fields are visible."
                ),
                "preconditions": "User is on krema.com, cart is empty",
                "expected_results": "Checkout page loads with Gourmet Mixed Nuts Duo Gift Box in order summary and shipping form visible",
                "tags": ["e2e", "checkout", "flow"],
                "priority": "high",
            },
            {
                "title": "Search with No Results and Error Handling",
                "description": (
                    "Go to krema.com. Use the search functionality to search for 'xyznonexistent123'. "
                    "Verify the search results page shows a 'no results' message or empty state. "
                    "Then search for 'cashew'. Verify search results appear with relevant cashew products. "
                    "Confirm at least 2 cashew products are shown in results."
                ),
                "preconditions": "User is on krema.com home page",
                "expected_results": "No results shown for invalid search, then cashew search returns 2+ relevant products",
                "tags": ["e2e", "search", "error-handling"],
                "priority": "medium",
            },
        ]

        for tc_data in test_cases:
            tc = AutomationTestCase(
                target_id=target.id,
                title=tc_data["title"],
                description=tc_data["description"],
                preconditions=tc_data["preconditions"],
                expected_results=tc_data["expected_results"],
                test_steps=None,
                tags=tc_data["tags"],
                priority=tc_data["priority"],
            )
            session.add(tc)

        await session.commit()

        return {
            "message": "Seeded Krema Nut Company target + 10 E2E test cases",
            "target_id": str(target.id),
            "test_cases_count": len(test_cases),
        }


@app.post("/api/seed/the-internet")
async def seed_the_internet_test_cases():
    """Seed the-internet.herokuapp.com target with 22 test cases from manager's reference."""
    from sqlalchemy import select

    async with async_session() as session:
        result = await session.execute(
            select(TestTarget).where(TestTarget.base_url == "https://the-internet.herokuapp.com")
        )
        existing = result.scalar_one_or_none()
        if existing:
            result2 = await session.execute(
                select(AutomationTestCase).where(AutomationTestCase.target_id == existing.id)
            )
            count = len(result2.scalars().all())
            return {"message": f"Already seeded. Target: {existing.id}, test_cases: {count}"}

        target = TestTarget(
            name="The Internet - Herokuapp",
            base_url="https://the-internet.herokuapp.com",
            description="Practice test automation site with login, forms, dynamic content, alerts, and more.",
        )
        session.add(target)
        await session.flush()

        test_cases = [
            # --- Login Tests (5) ---
            {
                "title": "Login Page Loads Correctly",
                "description": (
                    "Go to /login page. Verify the page heading says 'Login Page'. "
                    "Check that username input field, password input field, and login submit button are all visible."
                ),
                "preconditions": "User is on the-internet.herokuapp.com",
                "expected_results": "Login page shows heading, username field, password field, and submit button",
                "tags": ["login", "smoke"],
                "priority": "high",
            },
            {
                "title": "Successful Login with Valid Credentials",
                "description": (
                    "Go to /login page. Enter username 'tomsmith' and password 'SuperSecretPassword!'. "
                    "Click the login button. Verify the URL changes to /secure. "
                    "Verify a success flash message appears containing 'You logged into a secure area!'."
                ),
                "preconditions": "User is on the login page",
                "expected_results": "Redirected to /secure with success message",
                "tags": ["login", "e2e"],
                "priority": "high",
            },
            {
                "title": "Failed Login with Invalid Username",
                "description": (
                    "Go to /login page. Enter username 'invaliduser' and password 'password123'. "
                    "Click the login button. Verify an error flash message appears containing 'Your username is invalid!'. "
                    "Verify the URL still contains /login."
                ),
                "preconditions": "User is on the login page",
                "expected_results": "Error message 'Your username is invalid!' shown, stays on /login",
                "tags": ["login", "negative"],
                "priority": "high",
            },
            {
                "title": "Failed Login with Invalid Password",
                "description": (
                    "Go to /login page. Enter username 'tomsmith' and password 'wrongpassword'. "
                    "Click the login button. Verify an error flash message appears containing 'Your password is invalid!'."
                ),
                "preconditions": "User is on the login page",
                "expected_results": "Error message 'Your password is invalid!' shown",
                "tags": ["login", "negative"],
                "priority": "medium",
            },
            {
                "title": "Login Then Logout Flow",
                "description": (
                    "Go to /login page. Login with username 'tomsmith' and password 'SuperSecretPassword!'. "
                    "Verify redirect to /secure. Click the logout link. "
                    "Verify redirected back to /login with flash message 'You logged out of the secure area!'."
                ),
                "preconditions": "User is on the login page",
                "expected_results": "Full login/logout cycle works, logout message displayed",
                "tags": ["login", "e2e"],
                "priority": "high",
            },
            # --- Navigation Tests (6) ---
            {
                "title": "Homepage Loads with Correct Heading",
                "description": (
                    "Go to the homepage. Verify the page heading h1 contains 'Welcome to the-internet'."
                ),
                "preconditions": "User navigates to base URL",
                "expected_results": "Homepage loads with 'Welcome to the-internet' heading",
                "tags": ["navigation", "smoke"],
                "priority": "high",
            },
            {
                "title": "Homepage Has Navigation Links",
                "description": (
                    "Go to the homepage. Verify there are at least 10 example links in the list. "
                    "Each link should be a clickable anchor tag."
                ),
                "preconditions": "User is on homepage",
                "expected_results": "At least 10 example links visible",
                "tags": ["navigation"],
                "priority": "medium",
            },
            {
                "title": "Navigate to Checkboxes Page",
                "description": (
                    "Go to the homepage. Click the link to /checkboxes. "
                    "Verify the URL contains /checkboxes and the checkboxes element is visible."
                ),
                "preconditions": "User is on homepage",
                "expected_results": "Checkboxes page loads with checkbox elements",
                "tags": ["navigation"],
                "priority": "medium",
            },
            {
                "title": "Navigate to Dropdown Page",
                "description": (
                    "Go to the homepage. Click the link to /dropdown. "
                    "Verify the URL contains /dropdown and the dropdown select element is visible."
                ),
                "preconditions": "User is on homepage",
                "expected_results": "Dropdown page loads with select element",
                "tags": ["navigation"],
                "priority": "medium",
            },
            {
                "title": "Navigate to Sub-page and Back",
                "description": (
                    "Go to the homepage. Click the link to /checkboxes. Verify on checkboxes page. "
                    "Navigate back to the homepage. Verify the heading 'Welcome to the-internet' is visible again."
                ),
                "preconditions": "User is on homepage",
                "expected_results": "Can navigate to sub-page and back to homepage",
                "tags": ["navigation"],
                "priority": "medium",
            },
            {
                "title": "Broken Images Page Loads",
                "description": (
                    "Go to /broken_images page. Verify the heading says 'Broken Images'. "
                    "Verify at least 1 image element is present on the page."
                ),
                "preconditions": "User navigates to /broken_images",
                "expected_results": "Page loads with heading and image elements",
                "tags": ["navigation"],
                "priority": "low",
            },
            # --- Form Tests (5) ---
            {
                "title": "Toggle Checkboxes",
                "description": (
                    "Go to /checkboxes page. Verify 2 checkboxes are present. "
                    "Note the initial state of the first checkbox. Click it to toggle. "
                    "Verify its state has changed (checked to unchecked or vice versa)."
                ),
                "preconditions": "User is on /checkboxes page",
                "expected_results": "Checkbox state toggles on click",
                "tags": ["forms", "interaction"],
                "priority": "medium",
            },
            {
                "title": "Dropdown Selection",
                "description": (
                    "Go to /dropdown page. Verify the dropdown select element exists. "
                    "Select 'Option 1' and verify it is selected. "
                    "Then select 'Option 2' and verify it is selected."
                ),
                "preconditions": "User is on /dropdown page",
                "expected_results": "Both options can be selected and verified",
                "tags": ["forms", "interaction"],
                "priority": "medium",
            },
            {
                "title": "Input Field - Type Number",
                "description": (
                    "Go to /inputs page. Verify a number input field is visible. "
                    "Type the number 42 into the input field. Verify the input value is 42."
                ),
                "preconditions": "User is on /inputs page",
                "expected_results": "Number 42 is typed and verified in input",
                "tags": ["forms", "interaction"],
                "priority": "medium",
            },
            {
                "title": "Key Press Detection",
                "description": (
                    "Go to /key_presses page. Verify the target element is visible. "
                    "Press the 'A' key on the target element. "
                    "Verify the result text shows 'You entered: A'."
                ),
                "preconditions": "User is on /key_presses page",
                "expected_results": "Key press 'A' is detected and displayed",
                "tags": ["forms", "interaction"],
                "priority": "low",
            },
            {
                "title": "Add and Remove Dynamic Elements",
                "description": (
                    "Go to /add_remove_elements/ page. Click the 'Add Element' button. "
                    "Verify a new 'Delete' button appears. Click 'Add Element' again. "
                    "Verify 2 delete buttons exist. Click one delete button. "
                    "Verify only 1 delete button remains."
                ),
                "preconditions": "User is on /add_remove_elements/ page",
                "expected_results": "Elements can be added and removed dynamically",
                "tags": ["forms", "dynamic"],
                "priority": "medium",
            },
            # --- Dynamic Content Tests (6) ---
            {
                "title": "Hover Reveals Hidden Content",
                "description": (
                    "Go to /hovers page. Verify 3 user profile figure elements exist. "
                    "Hover over the first figure image. "
                    "Verify hidden caption content becomes visible showing a user name."
                ),
                "preconditions": "User is on /hovers page",
                "expected_results": "Hovering reveals hidden user info caption",
                "tags": ["dynamic", "interaction"],
                "priority": "medium",
            },
            {
                "title": "JavaScript Alert Handling",
                "description": (
                    "Go to /javascript_alerts page. Verify at least 3 alert buttons exist. "
                    "Click the 'Click for JS Alert' button. Accept the alert dialog. "
                    "Verify the result text says 'You successfully clicked an alert'."
                ),
                "preconditions": "User is on /javascript_alerts page",
                "expected_results": "Alert accepted and result message confirmed",
                "tags": ["dynamic", "alerts"],
                "priority": "high",
            },
            {
                "title": "JavaScript Confirm Dialog - Accept",
                "description": (
                    "Go to /javascript_alerts page. Click the 'Click for JS Confirm' button. "
                    "Accept the confirm dialog. Verify the result text says 'You clicked: Ok'."
                ),
                "preconditions": "User is on /javascript_alerts page",
                "expected_results": "Confirm accepted, result shows 'You clicked: Ok'",
                "tags": ["dynamic", "alerts"],
                "priority": "medium",
            },
            {
                "title": "Dynamic Loading - Wait for Element",
                "description": (
                    "Go to /dynamic_loading/1 page. Click the 'Start' button. "
                    "Wait for the loading to complete (up to 15 seconds). "
                    "Verify the finish element appears with text 'Hello World!'."
                ),
                "preconditions": "User is on /dynamic_loading/1 page",
                "expected_results": "After clicking Start, 'Hello World!' appears when loading completes",
                "tags": ["dynamic", "loading"],
                "priority": "high",
            },
            {
                "title": "Dynamic Controls - Remove Checkbox",
                "description": (
                    "Go to /dynamic_controls page. Verify a checkbox is visible. "
                    "Click the 'Remove' button. Wait for the checkbox to disappear (up to 10 seconds). "
                    "Verify a message appears containing 'gone'."
                ),
                "preconditions": "User is on /dynamic_controls page",
                "expected_results": "Checkbox removed, message says 'gone'",
                "tags": ["dynamic", "controls"],
                "priority": "medium",
            },
            {
                "title": "Notification Message Appears",
                "description": (
                    "Go to /notification_message_rendered page. "
                    "Click the link to trigger a notification message. "
                    "Verify a flash notification element appears on the page."
                ),
                "preconditions": "User is on /notification_message_rendered page",
                "expected_results": "Flash notification appears after clicking link",
                "tags": ["dynamic", "notification"],
                "priority": "low",
            },
        ]

        for tc_data in test_cases:
            tc = AutomationTestCase(
                target_id=target.id,
                title=tc_data["title"],
                description=tc_data["description"],
                preconditions=tc_data["preconditions"],
                expected_results=tc_data["expected_results"],
                test_steps=None,
                tags=tc_data["tags"],
                priority=tc_data["priority"],
            )
            session.add(tc)

        await session.commit()

        return {
            "message": "Seeded The Internet target + 22 test cases",
            "target_id": str(target.id),
            "test_cases_count": len(test_cases),
        }


@app.get("/api/targets")
async def list_targets():
    """List all test targets."""
    from sqlalchemy import select
    async with async_session() as session:
        result = await session.execute(select(TestTarget).where(TestTarget.is_active == True))
        targets = result.scalars().all()
        return [
            {
                "id": str(t.id),
                "name": t.name,
                "base_url": t.base_url,
                "description": t.description,
            }
            for t in targets
        ]


@app.get("/api/targets/{target_id}/test-cases")
async def list_test_cases(target_id: str):
    """List all test cases for a target."""
    from sqlalchemy import select
    async with async_session() as session:
        result = await session.execute(
            select(AutomationTestCase)
            .where(AutomationTestCase.target_id == target_id)
            .where(AutomationTestCase.is_active == True)
        )
        cases = result.scalars().all()
        return [
            {
                "id": str(tc.id),
                "title": tc.title,
                "description": tc.description,
                "preconditions": tc.preconditions,
                "expected_results": tc.expected_results,
                "tags": tc.tags,
                "priority": tc.priority,
            }
            for tc in cases
        ]
