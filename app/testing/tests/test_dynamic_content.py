"""Dynamic content tests - the-internet.herokuapp.com"""

from app.testing.test_framework import TestCase


class DynamicContentTests(TestCase):
    """Test suite for dynamic/interactive UI elements."""

    async def test_hover_reveals_content(self):
        await self.navigate("/hovers")
        await self.wait(500)

        await self.assertions.element_count(".figure", 3)
        await self.page.locator(".figure").first.hover()
        await self.wait(500)

        await self.assertions.element_visible(".figcaption h5")

    async def test_javascript_alerts(self):
        await self.navigate("/javascript_alerts")
        await self.wait(500)

        await self.assertions.element_count_gte("button", 3)

        async def accept_dialog(dialog):
            await dialog.accept()
        self.page.once("dialog", accept_dialog)
        await self.page.locator("button").filter(has_text="Click for JS Alert").click()
        await self.wait(500)

        await self.assertions.element_contains_text("#result", "You successfully clicked an alert")

    async def test_javascript_confirm_accept(self):
        await self.navigate("/javascript_alerts")
        await self.wait(500)

        async def accept_dialog(dialog):
            await dialog.accept()
        self.page.once("dialog", accept_dialog)
        await self.page.locator("button").filter(has_text="Click for JS Confirm").click()
        await self.wait(500)

        await self.assertions.element_contains_text("#result", "You clicked: Ok")

    async def test_dynamic_loading(self):
        await self.navigate("/dynamic_loading/1")
        await self.wait(500)

        await self.click("#start button")
        await self.wait_for("#finish", state="visible", timeout=15000)

        await self.assertions.element_contains_text("#finish", "Hello World!")

    async def test_dynamic_controls_checkbox(self):
        await self.navigate("/dynamic_controls")
        await self.wait(500)

        await self.assertions.element_visible("#checkbox-example input[type='checkbox']")

        await self.page.locator("#checkbox-example button").click()
        await self.wait_for("#checkbox-example input[type='checkbox']", state="hidden", timeout=10000)

        await self.assertions.element_visible("#message")
        await self.assertions.element_contains_text("#message", "gone")

    async def test_notification_message(self):
        await self.navigate("/notification_message_rendered")
        await self.wait(500)

        await self.assertions.element_visible("a[href='/notification_message']")
        await self.click("a[href='/notification_message']")
        await self.wait_for("#flash", state="visible", timeout=5000)

        await self.assertions.element_visible("#flash")
