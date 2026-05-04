"""
app/database/db.py
Database initialisation. Creates all tables if they don't exist.
Safe to call on every startup (uses IF NOT EXISTS).
"""

import sqlite3
import logging
from app.config import DB_PATH

logger = logging.getLogger(__name__)


def init_db():
    """Create all tables. Safe to run multiple times."""
    logger.info(f"Initializing database at {DB_PATH}")
    with sqlite3.connect(DB_PATH) as conn:

        # Farmers table
        conn.execute("""
            CREATE TABLE IF NOT EXISTS farmers (
                id            INTEGER PRIMARY KEY AUTOINCREMENT,
                farmer_id     TEXT    UNIQUE NOT NULL,
                name          TEXT    NOT NULL DEFAULT '',
                district      TEXT    DEFAULT '',
                phone         TEXT    DEFAULT '',
                language      TEXT    DEFAULT 'en',
                experience    TEXT    DEFAULT '',
                farm_size     TEXT    DEFAULT '',
                auth_provider TEXT    DEFAULT 'manual',
                google_uid    TEXT    DEFAULT '',
                created_at    TEXT    DEFAULT (datetime('now'))
            )
        """)

        # Diagnoses table — extended with new context fields
        conn.execute("""
            CREATE TABLE IF NOT EXISTS diagnoses (
                id             INTEGER PRIMARY KEY AUTOINCREMENT,
                farmer_id      TEXT    NOT NULL,
                image_path     TEXT    DEFAULT '',
                disease        TEXT    NOT NULL,
                confidence     REAL    DEFAULT 0.0,
                status         TEXT    DEFAULT '',
                location       TEXT    DEFAULT '',
                language       TEXT    DEFAULT 'en',
                recommendation TEXT    DEFAULT '',
                duration_days  INTEGER DEFAULT 0,
                affected_part  TEXT    DEFAULT '',
                severity_pct   REAL    DEFAULT 0.0,
                timestamp      TEXT    DEFAULT (datetime('now'))
            )
        """)

        # Add new columns to existing diagnoses tables (migration-safe)
        for col, typedef in [
            ("duration_days",  "INTEGER DEFAULT 0"),
            ("affected_part",  "TEXT    DEFAULT ''"),
            ("severity_pct",   "REAL    DEFAULT 0.0"),
        ]:
            try:
                conn.execute(f"ALTER TABLE diagnoses ADD COLUMN {col} {typedef}")
            except sqlite3.OperationalError:
                pass  # Column already exists

        # Feedback table
        conn.execute("""
            CREATE TABLE IF NOT EXISTS feedback (
                id                INTEGER PRIMARY KEY AUTOINCREMENT,
                diagnosis_id      INTEGER DEFAULT 0,
                farmer_id         TEXT    DEFAULT '',
                predicted_disease TEXT    DEFAULT '',
                correct_disease   TEXT    DEFAULT '',
                comments          TEXT    DEFAULT '',
                timestamp         TEXT    DEFAULT (datetime('now'))
            )
        """)

        conn.commit()
    logger.info("Database ready.")
