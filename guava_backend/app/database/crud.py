"""
app/database/crud.py
All database read/write operations.
Extended to support: duration_days, affected_part, severity_pct, farmer profiles.
"""

import sqlite3
import logging
from app.config import DB_PATH

logger = logging.getLogger(__name__)


def _conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


# ── Farmer ────────────────────────────────────────────────────────────────────

def save_farmer(data: dict) -> str:
    """Insert or replace a farmer record. Returns farmer_id."""
    with _conn() as conn:
        conn.execute("""
            INSERT OR REPLACE INTO farmers
            (farmer_id, name, district, phone, language, experience, farm_size,
             auth_provider, google_uid)
            VALUES (:farmer_id, :name, :district, :phone, :language, :experience,
                    :farm_size, :auth_provider, :google_uid)
        """, {
            "farmer_id":     data.get("farmer_id", ""),
            "name":          data.get("name", ""),
            "district":      data.get("district", ""),
            "phone":         data.get("phone", ""),
            "language":      data.get("language", "en"),
            "experience":    data.get("experience", ""),
            "farm_size":     data.get("farm_size", ""),
            "auth_provider": data.get("auth_provider", "manual"),
            "google_uid":    data.get("google_uid", ""),
        })
    return data.get("farmer_id", "")


def get_farmer(farmer_id: str) -> dict | None:
    """Fetch farmer profile. Returns dict or None."""
    with _conn() as conn:
        row = conn.execute(
            "SELECT * FROM farmers WHERE farmer_id = ?", (farmer_id,)
        ).fetchone()
    return dict(row) if row else None


# ── Diagnoses ─────────────────────────────────────────────────────────────────

def save_diagnosis(data: dict) -> int:
    """Save diagnosis. Returns new row id."""
    with _conn() as conn:
        cur = conn.execute("""
            INSERT INTO diagnoses
            (farmer_id, image_path, disease, confidence, status,
             location, language, recommendation,
             duration_days, affected_part, severity_pct, timestamp)
            VALUES
            (:farmer_id, :image_path, :disease, :confidence, :status,
             :location, :language, :recommendation,
             :duration_days, :affected_part, :severity_pct,
             datetime('now'))
        """, {
            "farmer_id":     data.get("farmer_id", ""),
            "image_path":    data.get("image_path", ""),
            "disease":       data.get("disease", ""),
            "confidence":    data.get("confidence", 0.0),
            "status":        data.get("status", ""),
            "location":      data.get("location", ""),
            "language":      data.get("language", "en"),
            "recommendation":data.get("recommendation", ""),
            "duration_days": data.get("duration_days", 0),
            "affected_part": data.get("affected_part", ""),
            "severity_pct":  data.get("severity_pct", 0.0),
        })
    return cur.lastrowid


def get_farmer_history(farmer_id: str, limit: int = 20) -> list[dict]:
    """Return last N diagnoses for a farmer, newest first."""
    with _conn() as conn:
        rows = conn.execute("""
            SELECT * FROM diagnoses
            WHERE farmer_id = ?
            ORDER BY id DESC
            LIMIT ?
        """, (farmer_id, limit)).fetchall()
    return [dict(r) for r in rows]


# ── Feedback ──────────────────────────────────────────────────────────────────

def save_feedback(data: dict) -> int:
    with _conn() as conn:
        cur = conn.execute("""
            INSERT INTO feedback
            (diagnosis_id, farmer_id, predicted_disease, correct_disease, comments, timestamp)
            VALUES
            (:diagnosis_id, :farmer_id, '', :corrected_label, :comments, datetime('now'))
        """, {
            "diagnosis_id":  data.get("diagnosis_id", 0),
            "farmer_id":     data.get("farmer_id", ""),
            "corrected_label": data.get("corrected_label", ""),
            "comments":      data.get("comments", ""),
        })
    return cur.lastrowid
