"""
Application logging.

get_logger() returns a logger that writes to the console and, when
LOG_FILE is set, to a rotating file. Secrets are never logged by this
tool; do not pass tokens or passwords to the logger.
"""

import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path

from config.settings import Config


_FORMAT = "%(asctime)s %(levelname)-8s %(name)s: %(message)s"

_configured = False


def configure_logging(level=None, log_file=None):
    """
    Set up the root 'migration' logger once.
    """

    global _configured

    logger = logging.getLogger("migration")

    if _configured:
        return logger

    logger.setLevel(
        getattr(logging, (level or Config.log_level).upper(), logging.INFO)
    )

    console = logging.StreamHandler()
    console.setFormatter(logging.Formatter(_FORMAT))
    logger.addHandler(console)

    path = log_file or Config.log_file

    if path:

        try:
            Path(path).parent.mkdir(parents=True, exist_ok=True)

            handler = RotatingFileHandler(
                path,
                maxBytes=5_000_000,
                backupCount=3,
                encoding="utf-8"
            )
            handler.setFormatter(logging.Formatter(_FORMAT))
            logger.addHandler(handler)

        except OSError:
            logger.warning("Could not open log file %s", path)

    logger.propagate = False

    _configured = True

    return logger


def get_logger(name=None):

    base = configure_logging()

    return base.getChild(name) if name else base
