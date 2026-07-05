"""
Centralized logging configuration for Career Navigator.

Call setup_logging() once at application startup (in app.py or any __main__
entry point). After that, every module gets a properly configured logger via:

    import logging
    logger = logging.getLogger(__name__)

Features:
- Rotating file handler: 5 MB per file, 3 backup files kept
- Console handler for live visibility during development
- Idempotent: safe to call multiple times (Streamlit reruns)
"""

import logging
import os
from logging.handlers import RotatingFileHandler
from pathlib import Path
from typing import Optional


def setup_logging(
    log_dir: Optional[Path] = None,
    log_level: int = logging.INFO,
) -> None:
    """
    Configures the root logger with file rotation and console output.

    Args:
        log_dir: Directory to store log files. Defaults to <project_root>/logs.
        log_level: Logging verbosity. Use logging.DEBUG for development,
                   logging.INFO for production.
    """
    root_logger = logging.getLogger()

    # Guard: avoid adding duplicate handlers on Streamlit reruns
    if root_logger.handlers:
        return

    if log_dir is None:
        # Resolve relative to this file: config/ -> project root -> logs/
        log_dir = Path(__file__).resolve().parent.parent / "logs"

    log_dir.mkdir(parents=True, exist_ok=True)
    log_file = log_dir / "career_navigator.log"

    formatter = logging.Formatter(
        fmt="%(asctime)s | %(levelname)-8s | %(name)-35s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    # Rotating file handler: keeps logs manageable
    file_handler = RotatingFileHandler(
        filename=log_file,
        maxBytes=5 * 1024 * 1024,  # 5 MB
        backupCount=3,
        encoding="utf-8",
    )
    file_handler.setFormatter(formatter)
    file_handler.setLevel(log_level)

    # Console handler: immediate feedback during development
    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)
    console_handler.setLevel(log_level)

    root_logger.setLevel(log_level)
    root_logger.addHandler(file_handler)
    root_logger.addHandler(console_handler)
