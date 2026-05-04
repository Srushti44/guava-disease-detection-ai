"""
src/logger_setup.py
───────────────────
Configures Python logging for the entire pipeline.
Writes to both a rotating file handler and the console.
"""

import logging
import logging.handlers
from pathlib import Path


def setup_logging(logs_dir: Path, log_filename: str, level: str = "INFO") -> None:
    """
    Configure root logger with file + console handlers.

    Parameters
    ----------
    logs_dir : Path
        Directory where log files will be written.
    log_filename : str
        Name of the main log file (e.g., "preprocessing.log").
    level : str
        Logging level string: "DEBUG", "INFO", "WARNING", "ERROR".
    """
    logs_dir.mkdir(parents=True, exist_ok=True)
    numeric_level = getattr(logging, level.upper(), logging.INFO)

    formatter = logging.Formatter(
        fmt="%(asctime)s | %(levelname)-8s | %(name)-30s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    root_logger = logging.getLogger()
    root_logger.setLevel(numeric_level)

    # Remove any pre-existing handlers (avoids duplicate output in re-runs)
    root_logger.handlers.clear()

    # ── File handler (rotating, max 10 MB, keep 5 backups) ──────────────────
    file_handler = logging.handlers.RotatingFileHandler(
        filename=logs_dir / log_filename,
        maxBytes=10 * 1024 * 1024,
        backupCount=5,
        encoding="utf-8",
    )
    file_handler.setLevel(numeric_level)
    file_handler.setFormatter(formatter)
    root_logger.addHandler(file_handler)

    # ── Console handler ──────────────────────────────────────────────────────
    console_handler = logging.StreamHandler()
    console_handler.setLevel(numeric_level)
    console_handler.setFormatter(formatter)
    root_logger.addHandler(console_handler)

    logging.getLogger("PIL").setLevel(logging.WARNING)
    logging.getLogger("matplotlib").setLevel(logging.WARNING)
