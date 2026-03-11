"""Form interaction tests - the-internet.herokuapp.com"""

from app.testing.test_framework import TestCase


class FormTests(TestCase):
    """Test suite for form interactions."""

    async def test_checkboxes_toggle(self):
        await self.navigate("/checkboxes")
        await self.wait(500)

        await self.assertions.element_visible("#checkboxes")

        checkboxes = self.page.locator("#checkboxes input[type='checkbox']")
        count = await checkboxes.count()
        self.step(f"Found {count} checkboxes")
        assert count == 2, f"Expected 2 checkboxes, found {count}"

        initial_state = await checkboxes.nth(0).is_checked()
        await checkboxes.nth(0).click()
        await self.wait(300)
        new_state = await checkboxes.nth(0).is_checked()
        assert initial_state != new_state, "Checkbox state should have changed"

    async def test_dropdown_selection(self):
        await self.navigate("/dropdown")
        await self.wait(500)

        await self.assertions.element_visible("#dropdown")

        await self.page.select_option("#dropdown", "1")
        await self.wait(300)
        await self.assertions.element_has_value("#dropdown", "1")

        await self.page.select_option("#dropdown", "2")
        await self.wait(300)
        await self.assertions.element_has_value("#dropdown", "2")

    async def test_input_fields(self):
        await self.navigate("/inputs")
        await self.wait(500)

        await self.assertions.element_visible("input[type='number']")
        await self.fill("input[type='number']", "42")
        await self.wait(300)
        await self.assertions.element_has_value("input[type='number']", "42")

    async def test_key_presses(self):
        await self.navigate("/key_presses")
        await self.wait(500)

        await self.assertions.element_visible("#target")
        await self.page.locator("#target").press("a")
        await self.wait(500)

        await self.assertions.element_visible("#result")
        await self.assertions.element_contains_text("#result", "You entered: A")

    async def test_add_remove_elements(self):
        await self.navigate("/add_remove_elements/")
        await self.wait(500)

        await self.click("button[onclick='addElement()']")
        await self.wait(300)
        await self.assertions.element_visible(".added-manually")

        await self.click("button[onclick='addElement()']")
        await self.wait(300)
        await self.assertions.element_count("#elements .added-manually", 2)

        await self.page.locator(".added-manually").first.click()
        await self.wait(300)
        await self.assertions.element_count("#elements .added-manually", 1)
