"""Logging configuration for W9 Analyzer."""

import logging
import sys
from pathlib import Path

from pythonjsonlogger import jsonlogger

from src.config import settings


def setup_logging() -> logging.Logger:
    """
    Configure application logging with both file and console handlers.
    
    Returns:
        Configured logger instance
    """
    logger = logging.getLogger("w9_analyzer")
    logger.setLevel(settings.get_log_level())

    # Prevent duplicate handlers
    if logger.handlers:
        return logger

    # JSON formatter for structured logging
    json_formatter = jsonlogger.JsonFormatter(
        "%(asctime)s %(name)s %(levelname)s %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    # Console handler with simple format
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(settings.get_log_level())
    console_formatter = logging.Formatter(
        "%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )
    console_handler.setFormatter(console_formatter)

    # File handler with JSON format
    if settings.log_file:
        log_path = Path(settings.log_file)
        log_path.parent.mkdir(parents=True, exist_ok=True)
        file_handler = logging.FileHandler(log_path)
        file_handler.setLevel(settings.get_log_level())
        file_handler.setFormatter(json_formatter)
        logger.addHandler(file_handler)

    logger.addHandler(console_handler)

    return logger


# Global logger instance
logger = setup_logging()

