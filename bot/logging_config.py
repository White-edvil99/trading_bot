"""
logging_config.py

Central logging setup for the trading bot.

Design goals:
- Every API request, response, and error is written to a log file
  (trading_bot.log) for auditability.
- Console output stays clean (INFO+) so the CLI experience isn't noisy,
  while the file captures DEBUG-level detail (full payloads).
- A single shared logger name ("trading_bot") is used across all modules
  so all output ends up in one place with consistent formatting.
"""

import logging
import os
from logging.handlers import RotatingFileHandler

LOG_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "logs")
LOG_FILE = os.path.join(LOG_DIR, "trading_bot.log")

_LOGGER_NAME = "trading_bot"
_configured = False


def setup_logging(verbose: bool = False) -> logging.Logger:
    """
    Configure and return the shared application logger.

    - File handler: DEBUG level, rotates at 5MB, keeps 3 backups.
      Captures full request/response payloads and stack traces.
    - Console handler: INFO level by default (DEBUG if verbose=True).
      Keeps terminal output readable while everything is still logged
      to file.

    Calling this multiple times is safe; handlers are only attached once.
    """
    global _configured
    logger = logging.getLogger(_LOGGER_NAME)

    if _configured:
        return logger

    os.makedirs(LOG_DIR, exist_ok=True)

    logger.setLevel(logging.DEBUG)

    file_formatter = logging.Formatter(
        fmt="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )
    console_formatter = logging.Formatter(
        fmt="%(asctime)s | %(levelname)-8s | %(message)s",
        datefmt="%H:%M:%S",
    )

    file_handler = RotatingFileHandler(
        LOG_FILE, maxBytes=5 * 1024 * 1024, backupCount=3, encoding="utf-8"
    )
    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(file_formatter)

    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.DEBUG if verbose else logging.INFO)
    console_handler.setFormatter(console_formatter)

    logger.addHandler(file_handler)
    logger.addHandler(console_handler)

    _configured = True
    return logger


def get_logger() -> logging.Logger:
    """Fetch the shared logger. Configures defaults if not yet set up."""
    if not _configured:
        return setup_logging()
    return logging.getLogger(_LOGGER_NAME)
