"""Login tests - the-internet.herokuapp.com/login"""

from app.testing.test_framework import TestCase


class LoginTests(TestCase):
    """Test suite for login functionality."""

    async def setup(self):
        await self.navigate("/login")
        await self.wait(500)

    async def test_login_page_loads(self):
        self.step("Check page heading")
        await self.assertions.element_visible("h2")
        await self.assertions.element_contains_text("h2", "Login Page")

        self.step("Check username field exists")
        await self.assertions.element_visible("#username")

        self.step("Check password field exists")
        await self.assertions.element_visible("#password")

        self.step("Check login button exists")
        await self.assertions.element_visible("button[type='submit']")

    async def test_successful_login(self):
        self.step("Enter valid username")
        await self.fill("#username", "tomsmith")

        self.step("Enter valid password")
        await self.fill("#password", "SuperSecretPassword!")

        self.step("Click login button")
        await self.click("button[type='submit']")
        await self.wait(1000)

        self.step("Verify redirect to secure area")
        await self.assertions.url_contains("/secure")

        self.step("Verify success message")
        await self.assertions.element_visible("#flash")
        await self.assertions.element_contains_text("#flash", "You logged into a secure area!")

    async def test_failed_login_invalid_username(self):
        await self.fill("#username", "invaliduser")
        await self.fill("#password", "password123")
        await self.click("button[type='submit']")
        await self.wait(1000)

        await self.assertions.element_visible("#flash")
        await self.assertions.element_contains_text("#flash", "Your username is invalid!")
        await self.assertions.url_contains("/login")

    async def test_failed_login_invalid_password(self):
        await self.fill("#username", "tomsmith")
        await self.fill("#password", "wrongpassword")
        await self.click("button[type='submit']")
        await self.wait(1000)

        await self.assertions.element_visible("#flash")
        await self.assertions.element_contains_text("#flash", "Your password is invalid!")

    async def test_logout_after_login(self):
        await self.fill("#username", "tomsmith")
        await self.fill("#password", "SuperSecretPassword!")
        await self.click("button[type='submit']")
        await self.wait(1000)

        await self.assertions.url_contains("/secure")
        await self.click("a[href='/logout']", "Click logout link")
        await self.wait(1000)

        await self.assertions.url_contains("/login")
        await self.assertions.element_contains_text("#flash", "You logged out of the secure area!")
