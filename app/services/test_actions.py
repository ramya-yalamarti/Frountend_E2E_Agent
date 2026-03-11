"""
Test Actions - Real Playwright actions for Shopify e-commerce sites (krema.com).

Each function performs a real browser action and returns success/failure.
Used by the execution engine to run test case descriptions step by step.
"""

import asyncio
import logging
import re
from typing import Optional
from playwright.async_api import Page

logger = logging.getLogger(__name__)

# Pace between actions so user can watch
ACTION_DELAY = 1.5


async def pace():
    """Short delay between actions so user can see what's happening."""
    await asyncio.sleep(ACTION_DELAY)


async def go_to_homepage(page: Page, base_url: str):
    """Navigate to the home page."""
    logger.info(f"  -> Navigating to {base_url}")
    await page.goto(base_url, wait_until="domcontentloaded")
    await pace()


async def search_for(page: Page, query: str):
    """Use the site search to find products."""
    logger.info(f"  -> Searching for '{query}'")

    # Try clicking search icon first (common Shopify pattern)
    search_icon = page.locator('a[href="/search"], button[aria-label*="Search"], .site-header__search-toggle, [data-action="toggle-search"]').first
    try:
        await search_icon.click(timeout=3000)
        await asyncio.sleep(0.5)
    except Exception:
        pass

    # Find and fill search input
    search_input = page.locator('input[type="search"], input[name="q"], input[placeholder*="Search"], input[aria-label*="Search"]').first
    await search_input.click(timeout=5000)
    await search_input.fill(query)
    await search_input.press("Enter")
    await page.wait_for_load_state("domcontentloaded")
    await pace()


async def click_product(page: Page, product_name: str):
    """Click on a product by name (partial match)."""
    logger.info(f"  -> Clicking product: {product_name}")

    # Try to find product link by text
    product_link = page.locator(f'a:has-text("{product_name}")').first
    try:
        await product_link.click(timeout=5000)
        await page.wait_for_load_state("domcontentloaded")
        await pace()
        return
    except Exception:
        pass

    # Fallback: try product card titles
    product_link = page.locator(f'.product-card__title:has-text("{product_name}"), .grid-product__title:has-text("{product_name}")').first
    await product_link.click(timeout=5000)
    await page.wait_for_load_state("domcontentloaded")
    await pace()


async def add_to_cart(page: Page, quantity: int = 1):
    """Add current product to cart. Optionally set quantity first."""
    logger.info(f"  -> Adding to cart (qty: {quantity})")

    # Set quantity if > 1
    if quantity > 1:
        qty_input = page.locator('input[name="quantity"], input[type="number"][id*="quantity"], .quantity__input').first
        try:
            await qty_input.fill(str(quantity))
            await asyncio.sleep(0.3)
        except Exception:
            logger.warning(f"  Could not set quantity to {quantity}")

    # Click Add to Cart button
    add_btn = page.locator('button:has-text("Add to cart"), button:has-text("Add to Cart"), button[name="add"], input[type="submit"][value*="Add"]').first
    await add_btn.click(timeout=5000)
    await asyncio.sleep(2)  # Wait for cart to update
    await pace()


async def go_to_cart(page: Page, base_url: str):
    """Navigate to the cart page."""
    logger.info(f"  -> Going to cart")
    await page.goto(f"{base_url}/cart", wait_until="domcontentloaded")
    await pace()


async def update_cart_quantity(page: Page, product_name: str, quantity: int):
    """Update quantity of an item in the cart."""
    logger.info(f"  -> Updating quantity of '{product_name}' to {quantity}")

    # Find the cart item row containing the product name, then find its quantity input
    # Shopify cart structures vary, try common patterns
    qty_inputs = page.locator('input[name*="quantity"], input[type="number"]')
    count = await qty_inputs.count()

    if count == 1:
        # Only one item — just update it
        await qty_inputs.first.fill(str(quantity))
    else:
        # Multiple items — find the right row
        rows = page.locator('.cart__row, .cart-item, tr:has(td)')
        row_count = await rows.count()
        for i in range(row_count):
            row = rows.nth(i)
            text = await row.inner_text()
            if product_name.lower() in text.lower():
                qty_input = row.locator('input[type="number"], input[name*="quantity"]').first
                await qty_input.fill(str(quantity))
                break

    # Click update button if there is one
    update_btn = page.locator('button:has-text("Update"), input[value="Update"]').first
    try:
        await update_btn.click(timeout=3000)
        await page.wait_for_load_state("domcontentloaded")
    except Exception:
        # Some stores auto-update
        await page.keyboard.press("Enter")
        await asyncio.sleep(1)

    await pace()


async def remove_from_cart(page: Page, product_name: str):
    """Remove a product from the cart."""
    logger.info(f"  -> Removing '{product_name}' from cart")

    # Find the cart item with the product name
    rows = page.locator('.cart__row, .cart-item, .cart__table-row, tr')
    row_count = await rows.count()

    for i in range(row_count):
        row = rows.nth(i)
        text = await row.inner_text()
        if product_name.lower() in text.lower():
            remove_btn = row.locator('a:has-text("Remove"), button:has-text("Remove"), a[href*="/cart/change"], .cart__remove')
            try:
                await remove_btn.first.click(timeout=3000)
                await page.wait_for_load_state("domcontentloaded")
                await pace()
                return
            except Exception:
                # Try setting quantity to 0
                qty_input = row.locator('input[type="number"]').first
                try:
                    await qty_input.fill("0")
                    await page.keyboard.press("Enter")
                    await page.wait_for_load_state("domcontentloaded")
                    await pace()
                    return
                except Exception:
                    pass

    logger.warning(f"  Could not find '{product_name}' to remove")


async def navigate_to_collection(page: Page, base_url: str, collection_name: str):
    """Navigate to a collection page."""
    logger.info(f"  -> Navigating to collection: {collection_name}")

    # Try clicking navigation link
    nav_link = page.locator(f'nav a:has-text("{collection_name}"), .site-nav a:has-text("{collection_name}"), a:has-text("{collection_name}")').first
    try:
        await nav_link.click(timeout=5000)
        await page.wait_for_load_state("domcontentloaded")
        await pace()
        return
    except Exception:
        pass

    # Fallback: direct URL
    slug = collection_name.lower().replace(" ", "-")
    await page.goto(f"{base_url}/collections/{slug}", wait_until="domcontentloaded")
    await pace()


async def go_to_checkout(page: Page):
    """Click the checkout button from the cart page."""
    logger.info(f"  -> Going to checkout")
    checkout_btn = page.locator('button:has-text("Check out"), button:has-text("Checkout"), a:has-text("Check out"), input[name="checkout"], button[name="checkout"]').first
    await checkout_btn.click(timeout=5000)
    await page.wait_for_load_state("domcontentloaded")
    await pace()


async def verify_text_on_page(page: Page, text: str) -> bool:
    """Check if text appears on the current page."""
    logger.info(f"  -> Verifying text: '{text}'")
    content = await page.content()
    found = text.lower() in content.lower()
    if found:
        logger.info(f"  -> Found: '{text}'")
    else:
        logger.warning(f"  -> NOT found: '{text}'")
    return found


async def verify_element_count(page: Page, selector: str, min_count: int) -> bool:
    """Verify at least N elements match the selector."""
    count = await page.locator(selector).count()
    logger.info(f"  -> Element count for '{selector}': {count} (need >= {min_count})")
    return count >= min_count


async def click_nav_links(page: Page, count: int = 3):
    """Click through navigation links to verify they work."""
    logger.info(f"  -> Clicking through {count} nav links")
    nav_links = page.locator('nav a[href*="/collections"], .site-nav a[href*="/collections"]')
    total = await nav_links.count()
    clicked = 0

    for i in range(min(total, count)):
        try:
            link = nav_links.nth(i)
            await link.click(timeout=3000)
            await page.wait_for_load_state("domcontentloaded")
            await pace()
            clicked += 1
            await page.go_back(wait_until="domcontentloaded")
            await asyncio.sleep(0.5)
        except Exception:
            continue

    logger.info(f"  -> Clicked {clicked}/{count} nav links")
    return clicked >= count
