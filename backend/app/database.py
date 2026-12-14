import sqlite3
from contextlib import contextmanager
from app.config import DB_PATH


def get_connection() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(DB_PATH), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


@contextmanager
def db_session():
    conn = get_connection()
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db() -> None:
    """Create all NalVazhi tables with strict privacy boundaries."""
    with db_session() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                full_name TEXT NOT NULL,
                role TEXT NOT NULL CHECK (role IN ('student', 'mentor', 'faculty')),
                department TEXT NOT NULL DEFAULT 'Computer Science',
                privacy_acknowledged INTEGER NOT NULL DEFAULT 0
            );

            -- Strictly academic-only attributes for Radar; no demographic or chat features.
            CREATE TABLE IF NOT EXISTS students (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER REFERENCES users(id),
                roll_no TEXT UNIQUE NOT NULL,
                name TEXT NOT NULL,
                semester INTEGER NOT NULL,
                mentor_id INTEGER NOT NULL REFERENCES users(id),
                att_w1 REAL NOT NULL,
                att_w2 REAL NOT NULL,
                att_w3 REAL NOT NULL,
                att_w4 REAL NOT NULL,
                att_w5 REAL NOT NULL,
                att_w6 REAL NOT NULL,
                att_w7 REAL NOT NULL,
                att_w8 REAL NOT NULL,
                test1_marks REAL NOT NULL,
                test2_marks REAL NOT NULL,
                test3_marks REAL NOT NULL,
                missed_submissions INTEGER NOT NULL,
                late_submissions INTEGER NOT NULL,
                previous_arrears INTEGER NOT NULL,
                predicted_tier TEXT NOT NULL DEFAULT 'Low',
                priority_score REAL NOT NULL DEFAULT 0.0,
                shap_reasons_json TEXT NOT NULL DEFAULT '[]',
                weeks_to_notice REAL NOT NULL DEFAULT 2.0
            );

            CREATE TABLE IF NOT EXISTS mentor_actions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                student_id INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE,
                mentor_id INTEGER NOT NULL REFERENCES users(id),
                action_text TEXT NOT NULL,
                outcome TEXT NOT NULL DEFAULT 'Pending',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );

            -- Demo institutional chart data (replaceable with real historical data later).
            CREATE TABLE IF NOT EXISTS semester_arrears_demo (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                semester TEXT NOT NULL,
                avg_arrears_baseline REAL NOT NULL,
                avg_arrears_with_early_support REAL NOT NULL
            );

            CREATE TABLE IF NOT EXISTS notes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                subject TEXT NOT NULL,
                filename TEXT NOT NULL,
                file_type TEXT NOT NULL,
                file_path TEXT NOT NULL,
                uploaded_by INTEGER NOT NULL REFERENCES users(id),
                total_pages_or_slides INTEGER NOT NULL,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS note_chunks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                note_id INTEGER NOT NULL REFERENCES notes(id) ON DELETE CASCADE,
                subject TEXT NOT NULL,
                page_or_slide INTEGER NOT NULL,
                topic TEXT NOT NULL,
                text TEXT NOT NULL,
                faiss_idx INTEGER
            );

            -- Anonymous topic-level log ONLY.
            -- Intentionally stores NO user_id, NO student_id, and NO raw question text.
            CREATE TABLE IF NOT EXISTS anonymous_confusion_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                subject TEXT NOT NULL,
                topic TEXT NOT NULL,
                week_label TEXT NOT NULL,
                created_at TEXT NOT NULL
            );
            """
        )
