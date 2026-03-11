"""Application configuration from environment variables."""

import os
from pathlib import Path
from dotenv import load_dotenv

# Load .env from project root
env_path = Path(__file__).parent.parent.parent / ".env"
load_dotenv(env_path)


class Settings:
    # Database
    DB_HOST: str = os.getenv("DB_HOST", "localhost")
    DB_PORT: str = os.getenv("DB_PORT", "5434")
    DB_NAME: str = os.getenv("DB_NAME", "postgres")
    DB_USER: str = os.getenv("DB_USER", "postgres")
    DB_PASSWORD: str = os.getenv("DB_PASSWORD", "postgres")

    @property
    def DATABASE_URL(self) -> str:
        # Use SQLite if DB_ENGINE=sqlite (default) or PostgreSQL if DB_ENGINE=postgresql
        if os.getenv("DB_ENGINE", "sqlite") == "postgresql":
            return f"postgresql+asyncpg://{self.DB_USER}:{self.DB_PASSWORD}@{self.DB_HOST}:{self.DB_PORT}/{self.DB_NAME}"
        # SQLite async via aiosqlite - no Postgres needed
        db_path = Path(__file__).parent.parent / "int_auto.db"
        return f"sqlite+aiosqlite:///{db_path}"

    @property
    def DATABASE_URL_SYNC(self) -> str:
        if os.getenv("DB_ENGINE", "sqlite") == "postgresql":
            return f"postgresql://{self.DB_USER}:{self.DB_PASSWORD}@{self.DB_HOST}:{self.DB_PORT}/{self.DB_NAME}"
        db_path = Path(__file__).parent.parent / "int_auto.db"
        return f"sqlite:///{db_path}"

    # Anthropic
    ANTHROPIC_API_KEY: str = os.getenv("ANTHROPIC_API_KEY", "")

    # AWS
    AWS_REGION: str = os.getenv("AWS_REGION", "us-west-2")
    AWS_PROFILE: str = os.getenv("AWS_PROFILE", "")

    # Server
    BACKEND_HOST: str = os.getenv("BACKEND_HOST", "0.0.0.0")
    BACKEND_PORT: int = int(os.getenv("BACKEND_PORT", "8002"))

    # Browser
    BROWSER_TIMEOUT: int = int(os.getenv("BROWSER_TIMEOUT", "30000"))
    VIEWPORT_WIDTH: int = int(os.getenv("VIEWPORT_WIDTH", "1280"))
    VIEWPORT_HEIGHT: int = int(os.getenv("VIEWPORT_HEIGHT", "720"))
    TEST_PACE_MS: int = int(os.getenv("TEST_PACE_MS", "800"))
    LIVE_VIEW_PORT: int = int(os.getenv("LIVE_VIEW_PORT", "8000"))

    # Script generation
    MAX_SCRIPT_FAILURES: int = int(os.getenv("MAX_SCRIPT_FAILURES", "3"))

    # Test execution (the-internet.herokuapp.com default)
    TARGET_URL: str = os.getenv("TARGET_URL", "https://the-internet.herokuapp.com")
    SCREENSHOT_DIR: str = os.getenv("SCREENSHOT_DIR", "screenshots")
    REPORT_DIR: str = os.getenv("REPORT_DIR", "reports")
    RETRY_COUNT: int = int(os.getenv("RETRY_COUNT", "1"))


settings = Settings()
