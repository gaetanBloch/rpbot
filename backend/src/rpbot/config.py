"""Application configuration via environment variables.

Uses pydantic-settings to load configuration from environment variables prefixed
with ``RPBOT_``. For example, setting ``RPBOT_DEBUG=true`` in the shell (or in a
``.env`` file at the project root) will set ``Settings.debug = True``.

Usage::

    from rpbot.config import Settings

    settings = Settings()          # reads from env / .env
    print(settings.debug)          # False by default
    print(settings.host)           # "127.0.0.1"
"""

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """RPBot runtime configuration.

    All fields map to environment variables with the ``RPBOT_`` prefix.
    Pydantic handles type coercion automatically (e.g. ``RPBOT_DEBUG=true``
    becomes ``bool True``).

    Attributes:
        debug: Enable debug mode (verbose logging, reload). Default: False.
        host: Network interface to bind the server to. Default: 127.0.0.1 (localhost only).
        port: TCP port for the HTTP server. Default: 8888.
        log_level: Logging level (DEBUG, INFO, WARNING, etc.). Default: DEBUG.
        log_dir: Directory for log files. Supports ``~`` expansion. Default: ~/rpbot/logs.
        log_max_bytes: Max app log file size before rotation. Default: 10 MB.
        log_backup_count: Number of rotated log files to keep. Default: 30.
        characters_dir: Directory for character card files (PNG, JSON).
            Supports ``~`` expansion. Default: ~/rpbot/characters.
        lore_dir: Directory for lorebook JSON files. Supports ``~`` expansion.
            Default: ~/rpbot/lore.
        global_lore: Comma-separated lorebook IDs to load for every chat.
            Default: empty (no global lore).
        session_ttl: Session expiry time in seconds. 0 means no expiry.
            Default: 0.
        session_cleanup_interval: Seconds between expired session cleanup runs.
            Default: 300.
    """

    model_config = {"env_prefix": "RPBOT_"}

    debug: bool = False
    host: str = "127.0.0.1"
    port: int = 8888

    # Logging settings
    log_level: str = "DEBUG"
    log_dir: str = "~/rpbot/logs"
    log_max_bytes: int = 10_485_760  # 10 MB
    log_backup_count: int = 30

    # Character store settings
    characters_dir: str = "~/rpbot/characters"

    # Lore store settings
    lore_dir: str = "~/rpbot/lore"
    global_lore: str = ""  # Comma-separated lore IDs, always active for all chats

    # System prompt store settings
    system_prompts_dir: str = "~/rpbot/system-prompts"

    # Session settings
    session_ttl: int = 0  # Seconds before session expires (0 = no expiry)
    session_cleanup_interval: int = 300  # Seconds between cleanup runs

    # LLM provider settings (local OpenAI-compatible server)
    llm_base_url: str = "http://localhost:1234"
    llm_model: str = "default"
    llm_timeout: float = 120.0
    llm_max_tokens: int = 2048
