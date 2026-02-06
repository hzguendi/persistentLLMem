"""
Structured logging for the memory system.
Each step is logged with clear markers for observability.
"""

import logging
import sys
from typing import Optional

from app.config import LOG_LEVEL, LOG_FORMAT
from app.colors import COLORS, LOG_COLORS, color_text


class StepLogger:
    """Logger that adds step numbers to messages."""

    def __init__(self, name: str):
        self.logger = logging.getLogger(name)
        self.step_counter = 0

    def step(self, step_name: str, message: str, details: Optional[dict] = None):
        """Log a step with incremental step number."""
        self.step_counter += 1
        formatted = f"[STEP {self.step_counter}] {step_name}: {message}"
        self.logger.info(formatted)
        if details:
            for key, value in details.items():
                self.logger.info(f"  {key}: {value}")

    def info(self, message: str):
        self.logger.info(message)

    def debug(self, message: str):
        self.logger.debug(message)

    def warning(self, message: str):
        self.logger.warning(message)

    def error(self, message: str):
        self.logger.error(message)


class ColoredFormatter(logging.Formatter):
    """Custom formatter that adds colors to log levels."""

    def __init__(self, fmt: str = None, datefmt: str = None, style: str = '%'):
        super().__init__(fmt=fmt, datefmt=datefmt, style=style)

    def format(self, record: logging.LogRecord) -> str:
        """Format the log record with colors."""
        # Save original levelname
        original_levelname = record.levelname
        original_name = record.name

        # Apply colors if output is a terminal
        if sys.stdout.isatty():
            # Color the levelname
            color = LOG_COLORS.get(record.levelname, COLORS["RESET"])
            record.levelname = f"{color}{record.levelname}{COLORS['RESET']}"

            # Color the logger name (module) with dim cyan
            record.name = f"{COLORS['DIM']}{COLORS['CYAN']}{record.name}{COLORS['RESET']}"

        # Format the record
        result = super().format(record)

        # Restore original values (just in case)
        record.levelname = original_levelname
        record.name = original_name

        return result


def setup_logging():
    """Configure logging for the application."""
    # Clear any existing handlers
    logging.root.handlers.clear()

    # Create a stream handler with colored formatter
    stream_handler = logging.StreamHandler(sys.stdout)
    formatter = ColoredFormatter(fmt=LOG_FORMAT)
    stream_handler.setFormatter(formatter)

    # Configure root logger
    logging.basicConfig(
        level=getattr(logging, LOG_LEVEL),
        handlers=[stream_handler]
    )

    # Silence noisy loggers
    logging.getLogger("urllib3").setLevel(logging.WARNING)
    logging.getLogger("httpx").setLevel(logging.WARNING)

    logger = logging.getLogger(__name__)
    logger.info("Logging configured")


# Create module-level logger
logger = StepLogger(__name__)