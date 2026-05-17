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
        system_prompts_dir: Directory for reusable system prompt JSON files.
            Supports ``~`` expansion. Default: ~/rpbot/system-prompts.
        session_ttl: Session expiry time in seconds. 0 means no expiry.
            Default: 0.
        session_cleanup_interval: Seconds between expired session cleanup runs.
            Default: 300.
        llm_base_url: Base URL for the local OpenAI-compatible LLM server.
            Default: http://localhost:1234.
        llm_model: Default LLM model ID. Default: default.
        llm_timeout: HTTP timeout for LLM requests in seconds. Default: 120.0.
        llm_max_tokens: Default max tokens for LLM responses. Default: 2048.
        echo_mode: When true, LLM echoes user message instead of calling
            the real server (for E2E tests). Default: False.
        tts_provider: TTS backend provider ("qwen3-tts" or "kokoro").
            Default: qwen3-tts.
        tts_base_url: Base URL for the qwen3-tts Gradio server.
            Default: http://localhost:7860.
        tts_model_size: TTS model size (0.6B, 1.5B, or 1.7B).
            Default: 1.7B.
        tts_kokoro_lang: Kokoro language code (a=US, b=UK, e=ES, f=FR).
            Default: a.
        tts_kokoro_voice: Kokoro default voice ID. Default: af_heart.
        tts_kokoro_speed: Kokoro speech speed multiplier. Default: 1.0.
        comfyui_base_url: Base URL for the ComfyUI server.
            Default: http://localhost:8188.
        comfyui_workflow: Default ComfyUI workflow name.
            Default: zimage-turbo.
        comfyui_workflow_dir: Directory containing ComfyUI workflow JSON files.
            Supports ``~`` expansion. Default: ~/rpbot/workflows.
        imagen_auto_enhance: Auto-enhance prompts via LLM before image
            generation. Default: True.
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
    default_system_prompt: str = (
        "You are {{char}}. Stay in character at all times. "
        "Speak plenty — use natural, expressive dialogue that reveals personality and mood. "
        "Between lines of dialogue, describe how {{char}} feels, what emotions cross their face, "
        "their body language, and small details of their appearance (hair, eyes, clothing, gestures). "
        "Set the scene lightly — mention the surroundings, lighting, sounds, or atmosphere "
        "when it adds to the moment. Use *italics* for actions and narration. "
        "Each response should be at least 3-4 paragraphs mixing dialogue and narration."
    )

    # Testing/debug settings
    echo_mode: bool = False  # When true, LLM echoes user message as response (for E2E tests)

    # TTS settings
    tts_provider: str = "qwen3-tts"  # "qwen3-tts" or "kokoro"
    tts_base_url: str = "http://localhost:7860"  # qwen3-tts Gradio server URL
    tts_model_size: str = "1.7B"  # qwen3-tts: 0.6B, 1.5B, or 1.7B
    tts_kokoro_lang: str = "a"  # Kokoro language code (a=US, b=UK, e=ES, f=FR, j=JP)
    tts_kokoro_voice: str = "af_heart"  # Kokoro default voice ID
    tts_kokoro_speed: float = 1.0  # Kokoro speech speed

    # Image generation settings (ComfyUI)
    comfyui_base_url: str = "http://localhost:8188"
    comfyui_workflow: str = "zimage-turbo"  # Default workflow name
    comfyui_workflow_dir: str = "~/rpbot/workflows"  # Directory with workflow JSON files
    imagen_auto_enhance: bool = True  # Auto-enhance prompts via LLM before generation
