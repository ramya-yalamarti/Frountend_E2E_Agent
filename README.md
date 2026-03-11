# Frontend E2E Agent

Automated end-to-end testing framework that launches a **visible Chromium browser** on your machine and executes test cases while you watch. Includes a built-in web dashboard with live progress tracking, pause/resume controls, and a failed-test queue for re-runs.

No cloud browser service required — everything runs locally with Playwright.

![Python](https://img.shields.io/badge/Python-3.10+-blue)
![FastAPI](https://img.shields.io/badge/FastAPI-0.115-green)
![Playwright](https://img.shields.io/badge/Playwright-1.49-orange)

---

## Features

- **Headed Browser Execution** — Watch every click, scroll, and form fill happen in real time in a Chromium window on your screen
- **Web Dashboard** — Dark-themed UI at `http://localhost:8002` with target selection, progress bar, and test results
- **Take Control / Release Control** — Pause automation mid-run, manually interact with the browser, then resume
- **Failed Queue** — Re-run, skip, or manually pass/fail any test case that didn't pass
- **Multiple Test Targets** — Test any website by adding it as a target with custom test cases
- **SQLite Database** — Zero-config storage for targets and test cases (no Postgres needed)
- **Extensible** — Add your own website and test cases via API or by writing test handlers

---

## Quick Start

### 1. Clone and Install

```bash
git clone https://github.com/ramya-yalamarti/Frountend_E2E_Agent.git
cd Frountend_E2E_Agent

# Create virtual environment
python -m venv venv

# Activate it
# Windows:
venv\Scripts\activate
# macOS/Linux:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Install Playwright browsers
playwright install chromium
```

### 2. Start the Server

```bash
python -m uvicorn app.main:app --host 0.0.0.0 --port 8002
```

### 3. Seed Test Data

The app comes with two pre-built test targets. Seed them via API:

```bash
# Seed Krema.com (e-commerce, 10 test cases)
curl -X POST http://localhost:8002/api/seed/krema

# Seed the-internet.herokuapp.com (practice site, 22 test cases)
curl -X POST http://localhost:8002/api/seed/the-internet
```

> **Windows PowerShell users:** Use `curl.exe` instead of `curl`.

### 4. Open the Dashboard

Open your browser and go to:

```
http://localhost:8002
```

Or run:

```bash
python trigger.py
```

### 5. Run Tests

1. Select a target from the dropdown
2. Click **Run All Tests**
3. A Chromium browser window will pop up on your screen
4. Watch the tests execute in real time
5. Use **Take Control** to pause and interact manually
6. Use **Release Control** to resume automation

---

## Adding Your Own Website for Testing

### Step 1: Create a Test Target

```bash
curl -X POST http://localhost:8002/api/targets \
  -H "Content-Type: application/json" \
  -d '{
    "name": "My Website",
    "base_url": "https://your-live-url.com",
    "description": "Your website description"
  }'
```

Or add it directly in `app/main.py` as a seed endpoint (see existing examples).

### Step 2: Add Test Cases

```bash
curl -X POST http://localhost:8002/api/targets/{target_id}/test-cases \
  -H "Content-Type: application/json" \
  -d '{
    "title": "Login with valid credentials",
    "description": "Go to /login. Enter username and password. Click submit. Verify dashboard loads.",
    "preconditions": "User has valid account",
    "expected_results": "User is redirected to dashboard",
    "tags": ["login", "smoke"],
    "priority": "high"
  }'
```

### Step 3: Write Test Handlers

Add your test logic in `app/services/test_executor.py`:

```python
# In the execute_test_case function, add routing for your site:
if "your-site.com" in base_url:
    return await _route_your_site(page, base_url, title_lower)

# Then write handler functions:
async def _your_login_test(page, base_url):
    await page.goto(f"{base_url}/login", wait_until="domcontentloaded")
    await asyncio.sleep(1.5)  # Pace so you can watch
    await page.fill("#username", "testuser")
    await page.fill("#password", "testpass")
    await page.click("button[type='submit']")
    await page.wait_for_load_state("domcontentloaded")
    assert "/dashboard" in page.url
```

You can also use the helper actions from `app/services/test_actions.py` for common Shopify/e-commerce patterns.

---

## Pre-Built Test Targets

### Krema Nut Company (krema.com) — 10 Tests
| # | Test Case | Actions |
|---|-----------|---------|
| 1 | Add VIP 5 Pack Gift Box to Cart | Navigate to Gifts > Click product > Set qty to 2 > Add to cart > Verify in cart |
| 2 | Search for Peanut Butter | Search > Click product > Verify "Add to cart" button |
| 3 | Chocolate Product - Update Quantity | Search > Add to cart > Go to cart > Update quantity to 3 |
| 4 | Browse Gift Collection | Navigate to Gifts > Verify 5+ products visible |
| 5 | Add Multiple Products to Cart | Add two different products > Verify both in cart |
| 6 | Remove Item from Cart | Add two items > Remove one from cart |
| 7 | Navigate Homepage | Verify branding > Click through 3 nav links |
| 8 | Product Page Details | Search product > Verify price and "Add to cart" |
| 9 | Checkout Flow | Add to cart > Go to cart > Proceed to checkout |
| 10 | Search No Results | Search gibberish > Then search real term > Verify results |

### The Internet - Herokuapp (the-internet.herokuapp.com) — 22 Tests
| Category | Tests |
|----------|-------|
| **Login (5)** | Page loads, valid login, invalid username, invalid password, login/logout flow |
| **Navigation (6)** | Homepage heading, navigation links, checkboxes page, dropdown page, sub-page & back, broken images |
| **Forms (5)** | Toggle checkboxes, dropdown selection, number input, key press detection, add/remove elements |
| **Dynamic Content (6)** | Hover reveals, JS alert handling, JS confirm dialog, dynamic loading, dynamic controls, notification messages |

---

## API Reference

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/` | Web dashboard |
| `GET` | `/api/targets` | List all test targets |
| `GET` | `/api/targets/{id}/test-cases` | List test cases for a target |
| `POST` | `/api/execution/start` | Start test execution `{"target_id": "..."}` |
| `GET` | `/api/execution/{id}/status` | Poll execution progress |
| `POST` | `/api/execution/{id}/take-control` | Pause execution (interact with browser manually) |
| `POST` | `/api/execution/{id}/release-control` | Resume automated execution |
| `POST` | `/api/execution/{id}/tc/{tc_id}/rerun` | Re-run a specific test case |
| `POST` | `/api/execution/{id}/tc/{tc_id}/verdict` | Override result `{"verdict": "pass\|fail\|skip"}` |
| `POST` | `/api/seed/krema` | Seed Krema.com target + 10 test cases |
| `POST` | `/api/seed/the-internet` | Seed the-internet target + 22 test cases |

---

## Project Structure

```
├── app/
│   ├── main.py                    # FastAPI app, seed endpoints, API routes
│   ├── config.py                  # Settings (env vars, defaults)
│   ├── database.py                # SQLite/PostgreSQL async setup
│   ├── models/
│   │   └── automation.py          # TestTarget, AutomationTestCase models
│   ├── routers/
│   │   ├── dashboard.py           # HTML dashboard (no React needed)
│   │   └── execution.py           # Execution control API
│   └── services/
│       ├── browser_manager.py     # Headed Chromium lifecycle
│       ├── execution_engine.py    # Sequential test runner with pause/resume
│       ├── test_executor.py       # Test case routing + all test implementations
│       └── test_actions.py        # Reusable Playwright actions (click, fill, etc.)
├── requirements.txt
├── trigger.py                     # Opens dashboard in browser
└── README.md
```

---

## Configuration

All settings can be overridden via environment variables or a `.env` file:

| Variable | Default | Description |
|----------|---------|-------------|
| `DB_ENGINE` | `sqlite` | `sqlite` or `postgresql` |
| `BACKEND_PORT` | `8002` | Server port |
| `BROWSER_TIMEOUT` | `30000` | Playwright timeout (ms) |
| `VIEWPORT_WIDTH` | `1280` | Browser window width |
| `VIEWPORT_HEIGHT` | `720` | Browser window height |
| `TEST_PACE_MS` | `800` | Delay between actions |

---

## Requirements

- Python 3.10+
- Playwright with Chromium (`playwright install chromium`)
- A display (headed browser needs a screen — won't work in headless SSH)

---

## License

MIT
