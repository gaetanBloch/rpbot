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
from pathlib import Path

from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from rpbot import __version__
from rpbot.api.character_chat import router as character_chat_router
from rpbot.api.characters import router as characters_router
from rpbot.api.chat import router as chat_router
from rpbot.api.health import router as health_router
from rpbot.api.imagen import router as imagen_router
from rpbot.api.lore import router as lore_router
from rpbot.api.sessions import router as sessions_router
from rpbot.api.systemprompts import router as systemprompts_router
from rpbot.api.tts import router as tts_router
from rpbot.characters import CharacterStore
from rpbot.config import Settings
from rpbot.imagen import ImageGenClient
from rpbot.llm import LLMClient
from rpbot.logging import setup_logging
from rpbot.lore import LoreStore
from rpbot.sessions import SessionManager
from rpbot.systemprompts import SystemPromptStore
from rpbot.tts import create_tts_provider

logger = logging.getLogger("rpbot.app")


@asynccontextmanager
async def lifespan(application: FastAPI) -> AsyncGenerator[None]:
    """Manage application-wide resources.

    Creates the LLM client and character store on startup. Both are stored
    on ``app.state`` so route handlers can access them via the request object.
    The LLM client's httpx connection is closed cleanly on shutdown.
    """
    settings = Settings()
    setup_logging(settings)
    application.state._settings = settings
    logger.info("RPBot v%s starting up", __version__)

    llm_client = LLMClient(settings)
    application.state.llm_client = llm_client

    character_store = CharacterStore(settings)
    application.state.character_store = character_store
    logger.info(
        "Character store: %s (%d character(s))",
        character_store.directory,
        len(character_store._index),
    )

    lore_store = LoreStore(settings)
    application.state.lore_store = lore_store
    logger.info(
        "Lore store: %s (%d lorebook(s))",
        lore_store.directory,
        len(lore_store._index),
    )

    session_manager = SessionManager(settings)
    application.state.session_manager = session_manager
    await session_manager.start_cleanup_loop()
    logger.info(
        "Session manager: TTL=%ds, cleanup_interval=%ds",
        settings.session_ttl,
        settings.session_cleanup_interval,
    )

    system_prompt_store = SystemPromptStore(settings)
    application.state.system_prompt_store = system_prompt_store
    logger.info(
        "System prompt store: %s (%d prompt(s))",
        system_prompt_store.directory,
        len(system_prompt_store._index),
    )

    # TTS provider (qwen3-tts or kokoro)
    tts_client = create_tts_provider(settings)
    application.state.tts_client = tts_client
    logger.info("TTS provider: %s", tts_client.provider_name)

    # ImageGen client (ComfyUI)
    imagen_client = ImageGenClient(settings)
    application.state.imagen_client = imagen_client
    logger.info("ImageGen client: %s", settings.comfyui_base_url)

    yield
    logger.info("RPBot shutting down")
    await session_manager.stop_cleanup_loop()
    await llm_client.close()
    await tts_client.close()
    await imagen_client.close()


def create_app() -> FastAPI:
    """Create and configure a new FastAPI application instance.

    Registers all API routers and sets up the lifespan for resource management.

    Returns:
        A configured FastAPI instance ready to serve requests.
    """
    application = FastAPI(title="RPBot", version=__version__, lifespan=lifespan)
    application.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_methods=["*"],
        allow_headers=["*"],
    )
    application.include_router(health_router)
    application.include_router(chat_router, prefix="/v1")
    application.include_router(chat_router)
    application.include_router(characters_router)
    application.include_router(character_chat_router)
    application.include_router(lore_router)
    application.include_router(sessions_router)
    application.include_router(systemprompts_router)
    application.include_router(tts_router)
    application.include_router(imagen_router)

    # Disable browser caching for UI assets (local-only project, avoids stale HTML/JS mismatches)
    @application.middleware("http")
    async def no_cache_ui(request: Request, call_next):
        response: Response = await call_next(request)
        if request.url.path.startswith("/ui"):
            response.headers["Cache-Control"] = "no-store"
        return response

    # Serve the vanilla web UI at /ui
    ui_dir = Path(__file__).resolve().parent.parent.parent.parent / "clients" / "web" / "vanilla"
    if ui_dir.is_dir():
        application.mount("/ui", StaticFiles(directory=str(ui_dir), html=True), name="ui")

    return application


# Module-level instance for Uvicorn: `uvicorn rpbot.app:app`
app = create_app()
