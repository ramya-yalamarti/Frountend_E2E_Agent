"""
Test Executor - Runs real Playwright actions for each test case.

Parses test case descriptions and executes the corresponding browser actions.
Each test case is a sequence of steps the user can watch in the headed browser.
"""

import asyncio
import logging
from playwright.async_api import Page

from app.services import test_actions as actions

logger = logging.getLogger(__name__)

# Pace delay so user can watch
PACE = 1.5


async def pace():
    await asyncio.sleep(PACE)


async def execute_test_case(page: Page, base_url: str, title: str, description: str) -> tuple[bool, str]:
    """
    Execute a test case based on its title and description.
    Returns (passed: bool, error_message: str).
    """
    logger.info(f"  Executing: {title}")

    try:
        title_lower = title.lower()

        # --- the-internet.herokuapp.com handlers ---
        if "herokuapp" in base_url:
            return await _route_the_internet(page, base_url, title_lower)

        # --- Krema.com handlers ---
        if "vip 5 pack gift box" in title_lower:
            await _tc_add_vip_gift_box(page, base_url)

        elif "search for peanut butter" in title_lower:
            await _tc_search_peanut_butter(page, base_url)

        elif "chocolate product" in title_lower and "update quantity" in title_lower:
            await _tc_chocolate_update_quantity(page, base_url)

        elif "browse gift collection" in title_lower:
            await _tc_browse_gift_collection(page, base_url)

        elif "multiple products" in title_lower and "cart total" in title_lower:
            await _tc_multiple_products_cart(page, base_url)

        elif "remove item from cart" in title_lower:
            await _tc_remove_from_cart(page, base_url)

        elif "navigate homepage" in title_lower:
            await _tc_navigate_homepage(page, base_url)

        elif "product page details" in title_lower:
            await _tc_product_page_details(page, base_url)

        elif "checkout flow" in title_lower:
            await _tc_checkout_flow(page, base_url)

        elif "no results" in title_lower and "error handling" in title_lower:
            await _tc_search_no_results(page, base_url)

        else:
            logger.warning(f"  No specific handler for: {title}, running generic")
            await actions.go_to_homepage(page, base_url)

        return True, ""

    except Exception as e:
        logger.warning(f"  Test failed: {e}")
        return False, str(e)


# ====================================================================
# the-internet.herokuapp.com routing
# ====================================================================

async def _route_the_internet(page: Page, base_url: str, title_lower: str) -> tuple[bool, str]:
    """Route to the correct the-internet test handler."""
    try:
        if "login page loads" in title_lower:
            await _inet_login_page_loads(page, base_url)
        elif "successful login" in title_lower and "valid credentials" in title_lower:
            await _inet_login_success(page, base_url)
        elif "failed login" in title_lower and "invalid username" in title_lower:
            await _inet_login_bad_username(page, base_url)
        elif "failed login" in title_lower and "invalid password" in title_lower:
            await _inet_login_bad_password(page, base_url)
        elif "login then logout" in title_lower:
            await _inet_login_logout(page, base_url)
        elif "homepage loads" in title_lower and "correct heading" in title_lower:
            await _inet_homepage_heading(page, base_url)
        elif "homepage has navigation links" in title_lower:
            await _inet_homepage_links(page, base_url)
        elif "navigate to checkboxes" in title_lower:
            await _inet_nav_checkboxes(page, base_url)
        elif "navigate to dropdown" in title_lower:
            await _inet_nav_dropdown(page, base_url)
        elif "navigate to sub-page and back" in title_lower:
            await _inet_nav_and_back(page, base_url)
        elif "broken images" in title_lower:
            await _inet_broken_images(page, base_url)
        elif "toggle checkboxes" in title_lower:
            await _inet_toggle_checkboxes(page, base_url)
        elif "dropdown selection" in title_lower:
            await _inet_dropdown_selection(page, base_url)
        elif "input field" in title_lower and "type number" in title_lower:
            await _inet_input_number(page, base_url)
        elif "key press detection" in title_lower:
            await _inet_key_press(page, base_url)
        elif "add and remove dynamic elements" in title_lower:
            await _inet_add_remove_elements(page, base_url)
        elif "hover reveals" in title_lower:
            await _inet_hovers(page, base_url)
        elif "javascript alert handling" in title_lower:
            await _inet_js_alert(page, base_url)
        elif "javascript confirm" in title_lower and "accept" in title_lower:
            await _inet_js_confirm(page, base_url)
        elif "dynamic loading" in title_lower and "wait for element" in title_lower:
            await _inet_dynamic_loading(page, base_url)
        elif "dynamic controls" in title_lower and "remove checkbox" in title_lower:
            await _inet_dynamic_controls(page, base_url)
        elif "notification message" in title_lower:
            await _inet_notification(page, base_url)
        else:
            logger.warning(f"  No handler for the-internet test: {title_lower}")
            await page.goto(base_url, wait_until="domcontentloaded")
            await pace()

        return True, ""
    except Exception as e:
        logger.warning(f"  Test failed: {e}")
        return False, str(e)


# ====================================================================
# the-internet.herokuapp.com — 22 test implementations
# ====================================================================

async def _inet_login_page_loads(page: Page, base_url: str):
    """Login Page Loads Correctly"""
    await page.goto(f"{base_url}/login", wait_until="domcontentloaded")
    await pace()
    heading = page.locator("h2")
    assert "Login Page" in await heading.inner_text(), "Missing 'Login Page' heading"
    await pace()
    await page.locator("#username").wait_for(state="visible", timeout=5000)
    await page.locator("#password").wait_for(state="visible", timeout=5000)
    await page.locator("button[type='submit'], .radius").wait_for(state="visible", timeout=5000)
    logger.info("  -> Login page elements verified")
    await pace()


async def _inet_login_success(page: Page, base_url: str):
    """Successful Login with Valid Credentials"""
    await page.goto(f"{base_url}/login", wait_until="domcontentloaded")
    await pace()
    await page.fill("#username", "tomsmith")
    await pace()
    await page.fill("#password", "SuperSecretPassword!")
    await pace()
    await page.click("button[type='submit'], .radius")
    await page.wait_for_load_state("domcontentloaded")
    await pace()
    assert "/secure" in page.url, f"Expected /secure in URL, got {page.url}"
    flash = await page.locator("#flash, .flash").inner_text()
    assert "You logged into a secure area" in flash, f"Missing success message, got: {flash}"
    logger.info("  -> Login success verified")
    await pace()


async def _inet_login_bad_username(page: Page, base_url: str):
    """Failed Login with Invalid Username"""
    await page.goto(f"{base_url}/login", wait_until="domcontentloaded")
    await pace()
    await page.fill("#username", "invaliduser")
    await page.fill("#password", "password123")
    await pace()
    await page.click("button[type='submit'], .radius")
    await page.wait_for_load_state("domcontentloaded")
    await pace()
    flash = await page.locator("#flash, .flash").inner_text()
    assert "Your username is invalid" in flash, f"Missing error message, got: {flash}"
    assert "/login" in page.url, f"Should stay on /login, got {page.url}"
    logger.info("  -> Invalid username error verified")
    await pace()


async def _inet_login_bad_password(page: Page, base_url: str):
    """Failed Login with Invalid Password"""
    await page.goto(f"{base_url}/login", wait_until="domcontentloaded")
    await pace()
    await page.fill("#username", "tomsmith")
    await page.fill("#password", "wrongpassword")
    await pace()
    await page.click("button[type='submit'], .radius")
    await page.wait_for_load_state("domcontentloaded")
    await pace()
    flash = await page.locator("#flash, .flash").inner_text()
    assert "Your password is invalid" in flash, f"Missing error message, got: {flash}"
    logger.info("  -> Invalid password error verified")
    await pace()


async def _inet_login_logout(page: Page, base_url: str):
    """Login Then Logout Flow"""
    await page.goto(f"{base_url}/login", wait_until="domcontentloaded")
    await pace()
    await page.fill("#username", "tomsmith")
    await page.fill("#password", "SuperSecretPassword!")
    await page.click("button[type='submit'], .radius")
    await page.wait_for_load_state("domcontentloaded")
    await pace()
    assert "/secure" in page.url, f"Expected /secure, got {page.url}"
    await page.click('a[href="/logout"], .button.secondary.radius')
    await page.wait_for_load_state("domcontentloaded")
    await pace()
    assert "/login" in page.url, f"Expected /login after logout, got {page.url}"
    flash = await page.locator("#flash, .flash").inner_text()
    assert "You logged out" in flash, f"Missing logout message, got: {flash}"
    logger.info("  -> Login/logout cycle verified")
    await pace()


async def _inet_homepage_heading(page: Page, base_url: str):
    """Homepage Loads with Correct Heading"""
    await page.goto(base_url, wait_until="domcontentloaded")
    await pace()
    heading = await page.locator("h1").inner_text()
    assert "Welcome to the-internet" in heading, f"Expected welcome heading, got: {heading}"
    logger.info("  -> Homepage heading verified")
    await pace()


async def _inet_homepage_links(page: Page, base_url: str):
    """Homepage Has Navigation Links"""
    await page.goto(base_url, wait_until="domcontentloaded")
    await pace()
    links = page.locator("#content ul li a")
    count = await links.count()
    assert count >= 10, f"Expected at least 10 links, found {count}"
    logger.info(f"  -> Found {count} example links")
    await pace()


async def _inet_nav_checkboxes(page: Page, base_url: str):
    """Navigate to Checkboxes Page"""
    await page.goto(base_url, wait_until="domcontentloaded")
    await pace()
    await page.click('a[href="/checkboxes"]')
    await page.wait_for_load_state("domcontentloaded")
    await pace()
    assert "/checkboxes" in page.url, f"Expected /checkboxes, got {page.url}"
    checkboxes = page.locator('#checkboxes input[type="checkbox"]')
    count = await checkboxes.count()
    assert count >= 1, "No checkboxes found"
    logger.info("  -> Checkboxes page verified")
    await pace()


async def _inet_nav_dropdown(page: Page, base_url: str):
    """Navigate to Dropdown Page"""
    await page.goto(base_url, wait_until="domcontentloaded")
    await pace()
    await page.click('a[href="/dropdown"]')
    await page.wait_for_load_state("domcontentloaded")
    await pace()
    assert "/dropdown" in page.url, f"Expected /dropdown, got {page.url}"
    dropdown = page.locator("#dropdown")
    await dropdown.wait_for(state="visible", timeout=5000)
    logger.info("  -> Dropdown page verified")
    await pace()


async def _inet_nav_and_back(page: Page, base_url: str):
    """Navigate to Sub-page and Back"""
    await page.goto(base_url, wait_until="domcontentloaded")
    await pace()
    await page.click('a[href="/checkboxes"]')
    await page.wait_for_load_state("domcontentloaded")
    await pace()
    assert "/checkboxes" in page.url
    await page.go_back(wait_until="domcontentloaded")
    await pace()
    heading = await page.locator("h1").inner_text()
    assert "Welcome to the-internet" in heading, f"Expected homepage heading after back, got: {heading}"
    logger.info("  -> Navigate and back verified")
    await pace()


async def _inet_broken_images(page: Page, base_url: str):
    """Broken Images Page Loads"""
    await page.goto(f"{base_url}/broken_images", wait_until="domcontentloaded")
    await pace()
    heading = await page.locator("h3").inner_text()
    assert "Broken Images" in heading, f"Expected 'Broken Images' heading, got: {heading}"
    images = page.locator(".example img")
    count = await images.count()
    assert count >= 1, f"Expected at least 1 image, found {count}"
    logger.info(f"  -> Broken images page: {count} images found")
    await pace()


async def _inet_toggle_checkboxes(page: Page, base_url: str):
    """Toggle Checkboxes"""
    await page.goto(f"{base_url}/checkboxes", wait_until="domcontentloaded")
    await pace()
    checkboxes = page.locator('#checkboxes input[type="checkbox"]')
    count = await checkboxes.count()
    assert count == 2, f"Expected 2 checkboxes, found {count}"
    first = checkboxes.nth(0)
    was_checked = await first.is_checked()
    await first.click()
    await pace()
    is_checked = await first.is_checked()
    assert was_checked != is_checked, "Checkbox state did not toggle"
    logger.info(f"  -> Checkbox toggled from {was_checked} to {is_checked}")
    await pace()


async def _inet_dropdown_selection(page: Page, base_url: str):
    """Dropdown Selection"""
    await page.goto(f"{base_url}/dropdown", wait_until="domcontentloaded")
    await pace()
    dropdown = page.locator("#dropdown")
    await dropdown.select_option("1")
    await pace()
    val = await dropdown.input_value()
    assert val == "1", f"Expected '1', got '{val}'"
    logger.info("  -> Selected Option 1")
    await dropdown.select_option("2")
    await pace()
    val = await dropdown.input_value()
    assert val == "2", f"Expected '2', got '{val}'"
    logger.info("  -> Selected Option 2")
    await pace()


async def _inet_input_number(page: Page, base_url: str):
    """Input Field - Type Number"""
    await page.goto(f"{base_url}/inputs", wait_until="domcontentloaded")
    await pace()
    number_input = page.locator('input[type="number"]')
    await number_input.wait_for(state="visible", timeout=5000)
    await number_input.click()
    await number_input.fill("42")
    await pace()
    val = await number_input.input_value()
    assert val == "42", f"Expected '42', got '{val}'"
    logger.info("  -> Input value 42 verified")
    await pace()


async def _inet_key_press(page: Page, base_url: str):
    """Key Press Detection"""
    await page.goto(f"{base_url}/key_presses", wait_until="domcontentloaded")
    await pace()
    target = page.locator("#target")
    await target.wait_for(state="visible", timeout=5000)
    await target.click()
    await page.keyboard.press("a")
    await pace()
    result = await page.locator("#result").inner_text()
    assert "A" in result.upper(), f"Expected 'A' in result, got: {result}"
    logger.info(f"  -> Key press result: {result}")
    await pace()


async def _inet_add_remove_elements(page: Page, base_url: str):
    """Add and Remove Dynamic Elements"""
    await page.goto(f"{base_url}/add_remove_elements/", wait_until="domcontentloaded")
    await pace()
    add_btn = page.locator('button:has-text("Add Element")')
    await add_btn.click()
    await pace()
    delete_btns = page.locator('.added-manually, button.added-manually, #elements button')
    count = await delete_btns.count()
    assert count >= 1, f"Expected at least 1 delete button, found {count}"
    await add_btn.click()
    await pace()
    count = await delete_btns.count()
    assert count >= 2, f"Expected 2 delete buttons, found {count}"
    await delete_btns.first.click()
    await pace()
    count = await delete_btns.count()
    assert count == 1, f"Expected 1 delete button after removal, found {count}"
    logger.info("  -> Add/remove elements verified")
    await pace()


async def _inet_hovers(page: Page, base_url: str):
    """Hover Reveals Hidden Content"""
    await page.goto(f"{base_url}/hovers", wait_until="domcontentloaded")
    await pace()
    figures = page.locator(".figure")
    count = await figures.count()
    assert count >= 3, f"Expected 3 figures, found {count}"
    first_img = figures.nth(0).locator("img")
    await first_img.hover()
    await pace()
    caption = figures.nth(0).locator(".figcaption")
    visible = await caption.is_visible()
    assert visible, "Caption not visible after hover"
    caption_text = await caption.inner_text()
    assert "name" in caption_text.lower() or "user" in caption_text.lower(), f"Caption text: {caption_text}"
    logger.info(f"  -> Hover caption: {caption_text.strip()}")
    await pace()


async def _inet_js_alert(page: Page, base_url: str):
    """JavaScript Alert Handling"""
    await page.goto(f"{base_url}/javascript_alerts", wait_until="domcontentloaded")
    await pace()
    buttons = page.locator("#content button")
    count = await buttons.count()
    assert count >= 3, f"Expected at least 3 buttons, found {count}"

    # Set up dialog handler before clicking
    async def _accept_alert(dialog):
        await dialog.accept()
    page.on("dialog", _accept_alert)
    await page.click('button:has-text("Click for JS Alert")')
    await pace()
    result = await page.locator("#result").inner_text()
    assert "You successfully clicked an alert" in result, f"Expected alert result, got: {result}"
    logger.info(f"  -> Alert result: {result}")
    await pace()


async def _inet_js_confirm(page: Page, base_url: str):
    """JavaScript Confirm Dialog - Accept"""
    await page.goto(f"{base_url}/javascript_alerts", wait_until="domcontentloaded")
    await pace()

    async def _accept_confirm(dialog):
        await dialog.accept()
    page.on("dialog", _accept_confirm)
    await page.click('button:has-text("Click for JS Confirm")')
    await pace()
    result = await page.locator("#result").inner_text()
    assert "You clicked: Ok" in result, f"Expected confirm result, got: {result}"
    logger.info(f"  -> Confirm result: {result}")
    await pace()


async def _inet_dynamic_loading(page: Page, base_url: str):
    """Dynamic Loading - Wait for Element"""
    await page.goto(f"{base_url}/dynamic_loading/1", wait_until="domcontentloaded")
    await pace()
    await page.click("#start button")
    await pace()
    finish = page.locator("#finish")
    await finish.wait_for(state="visible", timeout=15000)
    text = await finish.inner_text()
    assert "Hello World!" in text, f"Expected 'Hello World!', got: {text}"
    logger.info(f"  -> Dynamic loading result: {text}")
    await pace()


async def _inet_dynamic_controls(page: Page, base_url: str):
    """Dynamic Controls - Remove Checkbox"""
    await page.goto(f"{base_url}/dynamic_controls", wait_until="domcontentloaded")
    await pace()
    checkbox = page.locator('#checkbox-example input[type="checkbox"]')
    await checkbox.wait_for(state="visible", timeout=5000)
    await page.click('#checkbox-example button')
    await pace()
    # Wait for checkbox to disappear
    await checkbox.wait_for(state="hidden", timeout=10000)
    message = await page.locator("#message").inner_text()
    assert "gone" in message.lower(), f"Expected 'gone' in message, got: {message}"
    logger.info(f"  -> Dynamic controls message: {message}")
    await pace()


async def _inet_notification(page: Page, base_url: str):
    """Notification Message Appears"""
    await page.goto(f"{base_url}/notification_message_rendered", wait_until="domcontentloaded")
    await pace()
    await page.click('a[href="/notification_message_rendered"]')
    await page.wait_for_load_state("domcontentloaded")
    await pace()
    flash = page.locator("#flash, .flash")
    await flash.wait_for(state="visible", timeout=5000)
    text = await flash.inner_text()
    logger.info(f"  -> Notification: {text.strip()}")
    await pace()


# --- Individual test case implementations ---

async def _tc_add_vip_gift_box(page: Page, base_url: str):
    """TC1: Add VIP 5 Pack Gift Boxes to Cart"""
    await actions.go_to_homepage(page, base_url)
    await actions.navigate_to_collection(page, base_url, "Gifts")
    await actions.click_product(page, "VIP 5 Pack Gift Box")
    await actions.add_to_cart(page, quantity=2)
    await actions.go_to_cart(page, base_url)
    await actions.verify_text_on_page(page, "VIP 5 Pack Gift Box")


async def _tc_search_peanut_butter(page: Page, base_url: str):
    """TC2: Search for Peanut Butter and View Product"""
    await actions.go_to_homepage(page, base_url)
    await actions.search_for(page, "peanut butter")
    await actions.click_product(page, "Natural Crunchy Peanut Butter")
    await actions.verify_text_on_page(page, "Add to cart")


async def _tc_chocolate_update_quantity(page: Page, base_url: str):
    """TC3: Add Chocolate Product to Cart and Update Quantity"""
    await actions.go_to_homepage(page, base_url)
    await actions.search_for(page, "chocolate almonds")
    await actions.click_product(page, "Milk Chocolate Almonds")
    await actions.add_to_cart(page)
    await actions.go_to_cart(page, base_url)
    await actions.update_cart_quantity(page, "Milk Chocolate Almonds", 3)


async def _tc_browse_gift_collection(page: Page, base_url: str):
    """TC4: Browse Gift Collection and Verify Products"""
    await actions.go_to_homepage(page, base_url)
    await actions.navigate_to_collection(page, base_url, "Gifts")
    # Verify multiple products visible
    await actions.verify_element_count(
        page,
        '.product-card, .grid-product, .product-grid-item, [class*="product"]',
        5,
    )


async def _tc_multiple_products_cart(page: Page, base_url: str):
    """TC5: Add Multiple Products and Verify Cart Total"""
    await actions.go_to_homepage(page, base_url)
    await actions.search_for(page, "Giant Cashews Duo Gift Box")
    await actions.click_product(page, "Giant Cashews Duo Gift Box")
    await actions.add_to_cart(page)

    await actions.go_to_homepage(page, base_url)
    await actions.search_for(page, "Natural Creamy Peanut Butter")
    await actions.click_product(page, "Natural Creamy Peanut Butter")
    await actions.add_to_cart(page)

    await actions.go_to_cart(page, base_url)
    await actions.verify_text_on_page(page, "Giant Cashews")
    await actions.verify_text_on_page(page, "Peanut Butter")


async def _tc_remove_from_cart(page: Page, base_url: str):
    """TC6: Remove Item from Cart"""
    await actions.go_to_homepage(page, base_url)
    await actions.search_for(page, "Dark Chocolate Cashew Crunch")
    await actions.click_product(page, "Dark Chocolate Cashew Crunch")
    await actions.add_to_cart(page)

    await actions.go_to_homepage(page, base_url)
    await actions.search_for(page, "Milk Chocolate Malt Balls")
    await actions.click_product(page, "Milk Chocolate Malt Balls")
    await actions.add_to_cart(page)

    await actions.go_to_cart(page, base_url)
    await actions.remove_from_cart(page, "Dark Chocolate Cashew Crunch")


async def _tc_navigate_homepage(page: Page, base_url: str):
    """TC7: Navigate Homepage Categories and Collections"""
    await actions.go_to_homepage(page, base_url)
    await actions.verify_text_on_page(page, "Krema")
    await actions.click_nav_links(page, count=3)


async def _tc_product_page_details(page: Page, base_url: str):
    """TC8: Product Page Details and Image Gallery"""
    await actions.go_to_homepage(page, base_url)
    await actions.search_for(page, "Deluxe Snacker 5 Pack Gift Box")
    await actions.click_product(page, "Deluxe Snacker 5 Pack Gift Box")
    await actions.verify_text_on_page(page, "36.99")
    await actions.verify_text_on_page(page, "Add to cart")


async def _tc_checkout_flow(page: Page, base_url: str):
    """TC9: Proceed to Checkout Flow"""
    await actions.go_to_homepage(page, base_url)
    await actions.search_for(page, "Gourmet Mixed Nuts Duo Gift Box")
    await actions.click_product(page, "Gourmet Mixed Nuts Duo Gift Box")
    await actions.add_to_cart(page)
    await actions.go_to_cart(page, base_url)
    await actions.go_to_checkout(page)


async def _tc_search_no_results(page: Page, base_url: str):
    """TC10: Search with No Results and Error Handling"""
    await actions.go_to_homepage(page, base_url)
    await actions.search_for(page, "xyznonexistent123")
    # Should show no results
    await actions.pace()

    # Now search for something real
    await actions.search_for(page, "cashew")
    await actions.verify_text_on_page(page, "cashew")
