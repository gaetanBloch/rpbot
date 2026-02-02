"""Logging configuration for RPBot.

Sets up a dual-file logging system:

- **System log** (``rpbot.log``): operational events, errors, timing. Rotates
  daily AND on size limit, with gzip compression of rotated files.
- **User log** (``rpbot-user.log``): user messages, LLM responses, payloads.
  Rotates daily only, no compression (for easy inspection).

Both loggers use Python stdlib ``logging`` — no external dependencies.

Usage::

    from rpbot.logging import setup_logging
    from rpbot.config import Settings

    setup_logging(Settings())

Then in any module::

    import logging
    logger = logging.getLogger("rpbot.mymodule")       # system log
    user_logger = logging.getLogger("rpbot.user")       # user log
"""

import gzip
import logging
import os
import shutil
from logging.handlers import TimedRotatingFileHandler
from pathlib import Path

from rpbot.config import Settings

LOG_FORMAT = "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s"
LOG_DATE_FORMAT = "%Y-%m-%d %H:%M:%S"


class SizedTimedRotatingFileHandler(TimedRotatingFileHandler):
    """File handler that rotates on both time interval and file size.

    Extends :class:`TimedRotatingFileHandler` to also trigger rotation when the
    log file exceeds ``max_bytes``. Whichever condition is met first causes
    a rollover.

    Args:
        filename: Path to the log file.
        max_bytes: Maximum file size in bytes before rotation. 0 disables
            size-based rotation.
        when: Time interval type (default ``"midnight"``).
        backup_count: Number of rotated files to keep.
    """

    def __init__(
        self,
        filename: str,
        max_bytes: int = 0,
        when: str = "midnight",
        backup_count: int = 30,
    ) -> None:
        super().__init__(
            filename,
            when=when,
            backupCount=backup_count,
        )
        self.max_bytes = max_bytes

    def shouldRollover(self, record: logging.LogRecord) -> int:  # noqa: N802
        """Check both time-based and size-based rollover conditions."""
        if super().shouldRollover(record):
            return 1
        if self.max_bytes > 0 and self.stream is not None:
            self.stream.seek(0, os.SEEK_END)
            if self.stream.tell() >= self.max_bytes:
                return 1
        return 0


def _gzip_namer(name: str) -> str:
    """Append ``.gz`` to rotated log file names."""
    return name + ".gz"


def _gzip_rotator(source: str, dest: str) -> None:
    """Compress a rotated log file with gzip."""
    with open(source, "rb") as f_in, gzip.open(dest, "wb") as f_out:
        shutil.copyfileobj(f_in, f_out)
    os.remove(source)


def setup_logging(settings: Settings) -> None:
    """Configure the dual-file logging system.

    Creates the log directory if it doesn't exist, then sets up:

    1. ``rpbot`` logger → system log file + console output
    2. ``rpbot.user`` logger → user log file only (propagate=False)

    Args:
        settings: Application settings containing log configuration.
    """
    log_dir = Path(settings.log_dir).expanduser()
    log_dir.mkdir(parents=True, exist_ok=True)

    level = getattr(logging, settings.log_level.upper(), logging.DEBUG)
    formatter = logging.Formatter(LOG_FORMAT, datefmt=LOG_DATE_FORMAT)

    # --- System logger (rpbot) ---
    system_logger = logging.getLogger("rpbot")
    system_logger.setLevel(level)

    # File handler: rotates on time + size, gzip compressed
    system_file_handler = SizedTimedRotatingFileHandler(
        filename=str(log_dir / "rpbot.log"),
        max_bytes=settings.log_max_bytes,
        backup_count=settings.log_backup_count,
    )
    system_file_handler.setFormatter(formatter)
    system_file_handler.namer = _gzip_namer
    system_file_handler.rotator = _gzip_rotator
    system_logger.addHandler(system_file_handler)

    # Console handler: useful during development
    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)
    system_logger.addHandler(console_handler)

    # --- User logger (rpbot.user) ---
    user_logger = logging.getLogger("rpbot.user")
    user_logger.setLevel(level)
    user_logger.propagate = False  # never leak user data into system log

    user_file_handler = TimedRotatingFileHandler(
        filename=str(log_dir / "rpbot-user.log"),
        when="midnight",
        backupCount=settings.log_backup_count,
    )
    user_file_handler.setFormatter(formatter)
    user_logger.addHandler(user_file_handler)
