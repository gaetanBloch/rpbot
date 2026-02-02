"""FastAPI application factory.

The ``create_app()`` function builds a fully configured FastAPI instance.
This factory pattern (as opposed to a module-level singleton) provides:

- **Test isolation:** each test creates a fresh app with no shared state.
- **Configuration flexibility:** the factory can accept different settings
  for production vs. testing (will be added as the project grows).
- **No import side effects:** importing this module doesn't open connections
  or start background tasks.

The module-level ``app`` variable exists so Uvicorn can reference it as
``rpbot.app:app`` (the ``module:attribute`` convention).

Start the dev server with::

    uv run uvicorn rpbot.app:app --reload
"""

import logging
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from rpbot import __version__
from rpbot.api.chat import router as chat_router
from rpbot.api.health import router as health_router
from rpbot.config import Settings
from rpbot.llm import LLMClient
from rpbot.logging import setup_logging

logger = logging.getLogger("rpbot.app")


@asynccontextmanager
async def lifespan(application: FastAPI) -> AsyncGenerator[None]:
    """Manage application-wide resources.

    Creates the LLM client on startup and ensures it is properly closed on
    shutdown. The client is stored on ``app.state`` so route handlers can
    access it via the request object. Models are fetched live on each
    ``GET /v1/models`` request — no startup caching.
    """
    settings = Settings()
    setup_logging(settings)
    logger.info("RPBot v%s starting up", __version__)

    llm_client = LLMClient(settings)
    application.state.llm_client = llm_client
    yield
    logger.info("RPBot shutting down")
    await llm_client.close()


def create_app() -> FastAPI:
    """Create and configure a new FastAPI application instance.

    Registers all API routers and sets up the lifespan for resource management.

    Returns:
        A configured FastAPI instance ready to serve requests.
    """
    application = FastAPI(title="RPBot", version=__version__, lifespan=lifespan)
    application.include_router(health_router)
    application.include_router(chat_router, prefix="/v1")
    application.include_router(chat_router)
    return application


# Module-level instance for Uvicorn: `uvicorn rpbot.app:app`
app = create_app()
