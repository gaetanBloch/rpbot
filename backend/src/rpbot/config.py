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

    # LLM provider settings (local OpenAI-compatible server)
    llm_base_url: str = "http://localhost:1234"
    llm_model: str = "default"
    llm_timeout: float = 120.0
    llm_max_tokens: int = 2048
