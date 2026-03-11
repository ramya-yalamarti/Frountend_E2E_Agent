"""Navigation tests - the-internet.herokuapp.com"""

from app.testing.test_framework import TestCase


class NavigationTests(TestCase):
    """Test suite for site navigation and page structure."""

    async def setup(self):
        await self.navigate("/")
        await self.wait(500)

    async def test_homepage_loads(self):
        await self.assertions.element_visible("h1")
        await self.assertions.element_contains_text("h1", "Welcome to the-internet")

    async def test_homepage_has_links(self):
        await self.assertions.element_count_gte("ul li a", 10, "Should have at least 10 example links")

    async def test_navigate_to_checkboxes(self):
        await self.click("a[href='/checkboxes']")
        await self.wait(500)

        await self.assertions.url_contains("/checkboxes")
        await self.assertions.element_visible("#checkboxes")

    async def test_navigate_to_dropdown(self):
        await self.click("a[href='/dropdown']")
        await self.wait(500)

        await self.assertions.url_contains("/dropdown")
        await self.assertions.element_visible("#dropdown")

    async def test_navigate_back_to_home(self):
        await self.click("a[href='/checkboxes']")
        await self.wait(500)
        await self.assertions.url_contains("/checkboxes")

        await self.navigate("/")
        await self.wait(500)

        await self.assertions.element_contains_text("h1", "Welcome to the-internet")

    async def test_broken_images_page(self):
        await self.navigate("/broken_images")
        await self.wait(500)

        await self.assertions.element_visible("h3")
        await self.assertions.element_contains_text("h3", "Broken Images")
        await self.assertions.element_count_gte("img", 1)
