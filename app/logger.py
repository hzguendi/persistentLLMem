"""
Structured logging for the memory system.
Each step is logged with clear markers for observability.
"""

import logging
import sys
from typing import Optional

from app.config import LOG_LEVEL, LOG_FORMAT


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


def setup_logging():
    """Configure logging for the application."""
    # Clear any existing handlers
    logging.root.handlers.clear()

    # Configure root logger
    logging.basicConfig(
        level=getattr(logging, LOG_LEVEL),
        format=LOG_FORMAT,
        handlers=[
            logging.StreamHandler(sys.stdout)
        ]
    )

    # Silence noisy loggers
    logging.getLogger("urllib3").setLevel(logging.WARNING)
    logging.getLogger("httpx").setLevel(logging.WARNING)

    logger = logging.getLogger(__name__)
    logger.info("Logging configured")


# Create module-level logger
logger = StepLogger(__name__)