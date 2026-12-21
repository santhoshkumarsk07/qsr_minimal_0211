"""Show logs in terminal and save errors in a log file."""

import logging
import sys
from pathlib import Path
from logging.handlers import RotatingFileHandler


def setup_logging(log_dir):

    logger = logging.getLogger()
    logger.setLevel(logging.INFO)
    logger.handlers.clear()

    # Create log folder
    try:
        Path(log_dir).mkdir(parents=True, exist_ok=True)

        # Save logs to file
        file_handler = RotatingFileHandler(
            Path(log_dir) / "stock_check.log",
            maxBytes=1000000,
            backupCount=3,
            encoding="utf-8"
        )

        file_handler.setFormatter(logging.Formatter(
            "%(asctime)s | %(levelname)s | %(message)s"
        ))

        logger.addHandler(file_handler)

    except OSError as error:
        print("Cannot create log file:", error)

    # Show logs in terminal
    screen = logging.StreamHandler(sys.stdout)

    screen.setFormatter(logging.Formatter(
        "%(levelname)s | %(message)s"
    ))
    logger.addHandler(screen)