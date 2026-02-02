"""Tests for the logging module."""

import gzip
import logging
from pathlib import Path

from rpbot.config import Settings
from rpbot.logging import (
    SizedTimedRotatingFileHandler,
    _gzip_namer,
    _gzip_rotator,
    setup_logging,
)


def _make_settings(log_dir: str, log_level: str = "DEBUG") -> Settings:
    """Create a Settings instance with custom log config, bypassing env loading."""
    return Settings.model_construct(
        debug=False,
        host="127.0.0.1",
        port=8888,
        log_level=log_level,
        log_dir=log_dir,
        log_max_bytes=10_485_760,
        log_backup_count=5,
        llm_base_url="http://localhost:1234",
        llm_model="default",
        llm_timeout=120.0,
        llm_max_tokens=2048,
    )


class TestSetupLogging:
    """Tests for setup_logging()."""

    def test_creates_log_directory(self, tmp_path: Path) -> None:
        log_dir = tmp_path / "test_logs"
        settings = _make_settings(str(log_dir))

        setup_logging(settings)
        assert log_dir.exists()

        logging.getLogger("rpbot").handlers.clear()
        logging.getLogger("rpbot.user").handlers.clear()

    def test_system_logger_has_file_and_console_handlers(self, tmp_path: Path) -> None:
        log_dir = tmp_path / "test_logs"
        settings = _make_settings(str(log_dir), log_level="INFO")

        setup_logging(settings)
        system_logger = logging.getLogger("rpbot")

        handler_types = [type(h) for h in system_logger.handlers]
        assert SizedTimedRotatingFileHandler in handler_types
        assert logging.StreamHandler in handler_types
        assert system_logger.level == logging.INFO

        system_logger.handlers.clear()
        logging.getLogger("rpbot.user").handlers.clear()

    def test_user_logger_does_not_propagate(self, tmp_path: Path) -> None:
        log_dir = tmp_path / "test_logs"
        settings = _make_settings(str(log_dir))

        setup_logging(settings)
        user_logger = logging.getLogger("rpbot.user")

        assert user_logger.propagate is False
        assert len(user_logger.handlers) >= 1

        logging.getLogger("rpbot").handlers.clear()
        user_logger.handlers.clear()

    def test_log_files_are_created_on_write(self, tmp_path: Path) -> None:
        log_dir = tmp_path / "test_logs"
        settings = _make_settings(str(log_dir))

        setup_logging(settings)

        logging.getLogger("rpbot").info("system test message")
        logging.getLogger("rpbot.user").info("user test message")

        assert (log_dir / "rpbot.log").exists()
        assert (log_dir / "rpbot-user.log").exists()

        system_content = (log_dir / "rpbot.log").read_text()
        assert "system test message" in system_content

        user_content = (log_dir / "rpbot-user.log").read_text()
        assert "user test message" in user_content

        # Verify user message did NOT leak into system log
        assert "user test message" not in system_content

        logging.getLogger("rpbot").handlers.clear()
        logging.getLogger("rpbot.user").handlers.clear()


class TestSizedTimedRotatingFileHandler:
    """Tests for the custom handler."""

    def test_triggers_rollover_on_size(self, tmp_path: Path) -> None:
        log_file = tmp_path / "sized.log"
        handler = SizedTimedRotatingFileHandler(
            filename=str(log_file),
            max_bytes=100,
            backup_count=2,
        )
        handler.setFormatter(logging.Formatter("%(message)s"))

        test_logger = logging.getLogger("test.sized")
        test_logger.addHandler(handler)
        test_logger.setLevel(logging.DEBUG)

        # Write enough data to exceed 100 bytes
        for i in range(20):
            test_logger.info("Message number %d with some padding to fill space", i)

        handler.close()
        test_logger.handlers.clear()

        # At least one rotated file should exist
        rotated = list(tmp_path.glob("sized.log.*"))
        assert len(rotated) >= 1


class TestGzipHelpers:
    """Tests for gzip namer and rotator."""

    def test_gzip_namer_appends_gz(self) -> None:
        assert _gzip_namer("rpbot.log.2026-01-31") == "rpbot.log.2026-01-31.gz"

    def test_gzip_rotator_compresses_file(self, tmp_path: Path) -> None:
        source = tmp_path / "source.log"
        dest = tmp_path / "source.log.gz"
        source.write_text("hello world\n" * 100)

        _gzip_rotator(str(source), str(dest))

        assert not source.exists()
        assert dest.exists()

        with gzip.open(dest, "rt") as f:
            content = f.read()
        assert "hello world" in content
