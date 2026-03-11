#!/usr/bin/env python3
"""Start INT-AUTO backend server."""
import logging
import uvicorn
from app.config import settings

# Ensure app loggers show tracebacks in console
logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(name)s: %(message)s")

if __name__ == "__main__":
    # reload=False: Playwright + uvicorn reload causes NotImplementedError (known issue)
    uvicorn.run(
        "app.main:app",
        host=settings.BACKEND_HOST,
        port=settings.BACKEND_PORT,
        reload=False,
    )
