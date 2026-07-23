import json
import logging
import sys
from logging.handlers import RotatingFileHandler

from app.infrastructure.logging import JSONFormatter, PlainFormatter, setup_logging
from app.infrastructure.settings import settings


def _make_record(level=logging.INFO, msg="hello world", lineno=10, exc_info=None):
    return logging.LogRecord(
        name="test.logger", level=level, pathname=__file__,
        lineno=lineno, msg=msg, args=(), exc_info=exc_info,
    )


class TestJSONFormatter:
    """app.infrastructure.logging.JSONFormatter"""

    def test_json_formatter_output(self):
        record = _make_record()
        data = json.loads(JSONFormatter().format(record))

        assert data["level"] == "INFO"
        assert data["logger"] == "test.logger"
        assert data["message"] == "hello world"
        assert data["line"] == 10
        assert "timestamp" in data

    def test_json_formatter_with_exception(self):
        try:
            raise ValueError("boom")
        except ValueError:
            exc_info = sys.exc_info()

        record = _make_record(level=logging.ERROR, msg="failed", exc_info=exc_info)
        data = json.loads(JSONFormatter().format(record))

        assert "exception" in data
        assert "ValueError" in data["exception"]
        assert "boom" in data["exception"]

    def test_json_formatter_with_extra(self):
        record = _make_record()
        record.extra = {"request_id": "abc-123", "user": "alice"}

        data = json.loads(JSONFormatter().format(record))

        assert data["request_id"] == "abc-123"
        assert data["user"] == "alice"


class TestPlainFormatter:
    """app.infrastructure.logging.PlainFormatter"""

    def test_plain_formatter_output(self):
        record = _make_record(level=logging.WARNING, msg="watch out", lineno=5)
        output = PlainFormatter().format(record)

        assert "WARNING" in output
        assert "test.logger" in output
        assert "watch out" in output


class TestSetupLogging:
    """app.infrastructure.logging.setup_logging"""

    def test_setup_logging_creates_handlers(self, tmp_path, monkeypatch):
        monkeypatch.chdir(tmp_path)
        (tmp_path / "logs").mkdir()

        root_logger = logging.getLogger()
        original_handlers = root_logger.handlers[:]
        original_level = root_logger.level
        try:
            setup_logging()

            console_handlers = [
                h for h in root_logger.handlers
                if isinstance(h, logging.StreamHandler) and not isinstance(h, logging.FileHandler)
            ]
            file_handlers = [h for h in root_logger.handlers if isinstance(h, RotatingFileHandler)]

            assert len(console_handlers) == 1
            assert len(file_handlers) == 2
        finally:
            for h in root_logger.handlers[:]:
                root_logger.removeHandler(h)
            for h in original_handlers:
                root_logger.addHandler(h)
            root_logger.setLevel(original_level)

    def test_setup_logging_uses_plain_formatter_when_not_json(self, tmp_path, monkeypatch):
        """When settings.LOG_FORMAT isn't 'json', both the console and file handlers
        should fall back to PlainFormatter (the else branch of setup_logging)."""
        monkeypatch.chdir(tmp_path)
        (tmp_path / "logs").mkdir()
        monkeypatch.setattr(settings, "log_format", "plain")

        root_logger = logging.getLogger()
        original_handlers = root_logger.handlers[:]
        original_level = root_logger.level
        try:
            setup_logging()

            console_handlers = [
                h for h in root_logger.handlers
                if isinstance(h, logging.StreamHandler) and not isinstance(h, logging.FileHandler)
            ]
            file_handlers = [h for h in root_logger.handlers if isinstance(h, RotatingFileHandler)]

            assert len(console_handlers) == 1
            assert isinstance(console_handlers[0].formatter, PlainFormatter)
            assert len(file_handlers) == 2
            assert all(isinstance(h.formatter, PlainFormatter) for h in file_handlers)
        finally:
            for h in root_logger.handlers[:]:
                root_logger.removeHandler(h)
            for h in original_handlers:
                root_logger.addHandler(h)
            root_logger.setLevel(original_level)
