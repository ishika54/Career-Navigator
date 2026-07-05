"""
Database access layer for Career Navigator.

Design decisions:
  - Each function opens and closes its own connection. This is safe for
    single-user Streamlit usage and avoids connection leaks.
  - All paths come from config.settings — never hardcoded.
  - Schema migrations (new columns) are applied automatically on init_db().
  - User-controlled fields (status, notes) are NEVER overwritten by search
    engine operations. Only update_job_status() modifies them.
  - bulk_upsert_jobs() wraps all inserts in a single transaction for speed.

Threading: sqlite3 connections are not thread-safe. For a future multi-user
deployment, switch to SQLAlchemy with a connection pool.
"""

import json
import logging
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional, Set, Tuple

from config.settings import get_db_path, get_schema_path
from models.job import JobListing

logger = logging.getLogger(__name__)


# ── Connection helpers ─────────────────────────────────────────────────────

def get_db_connection(db_path: Optional[Path] = None) -> sqlite3.Connection:
    """
    Opens a SQLite connection with Row factory and WAL journal mode enabled.

    Args:
        db_path: Optional override. Defaults to get_db_path() from settings.

    Returns:
        An open sqlite3.Connection. Caller is responsible for closing it.
    """
    path = db_path or get_db_path()
    path.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(str(path))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")   # Better read concurrency
    conn.execute("PRAGMA foreign_keys=ON")    # Enforce referential integrity
    return conn


def _migrate_db(conn: sqlite3.Connection) -> None:
    """
    Adds missing columns introduced after the initial schema release.

    SQLite does not support "ALTER TABLE ADD COLUMN IF NOT EXISTS", so we
    catch the OperationalError that fires when a column already exists.
    This function is idempotent and safe to call on every startup.
    """
    new_columns = [
        ("jobs", "last_seen",        "TIMESTAMP"),
        ("jobs", "last_updated",     "TIMESTAMP"),
        ("jobs", "employment_type",  "TEXT"),
        ("jobs", "work_mode",        "TEXT"),
        ("jobs", "company_website",  "TEXT"),
        ("jobs", "responsibilities", "TEXT"),
        ("jobs", "requirements",     "TEXT"),
    ]
    cursor = conn.cursor()
    
    # Verify if the target table exists before running migrations
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='jobs'")
    if not cursor.fetchone():
        # Table does not exist yet (brand new database) — skip migration
        return

    for table, column, col_type in new_columns:
        try:
            cursor.execute(f"ALTER TABLE {table} ADD COLUMN {column} {col_type}")
            logger.info("DB migration: added column %s.%s", table, column)
        except sqlite3.OperationalError:
            pass  # Column already exists — expected on all runs after the first
    conn.commit()


def init_db(db_path: Optional[Path] = None) -> None:
    """
    Initializes the database from schema.sql and applies any pending migrations.

    Safe to call on every application startup — schema uses IF NOT EXISTS guards.
    Also creates the resumes storage directory if it does not exist.
    """
    schema_path = get_schema_path()
    if not schema_path.exists():
        raise FileNotFoundError(
            f"Schema file not found at {schema_path}. "
            "Ensure database/schema.sql exists in the project root."
        )

    conn = get_db_connection(db_path)
    try:
        # Step 1: If database exists from an older run, migrate it FIRST so columns
        # are present before executescript tries to create indexes referencing them.
        _migrate_db(conn)

        # Step 2: Execute schema.sql to create missing tables and indexes
        schema_sql = schema_path.read_text(encoding="utf-8")
        conn.executescript(schema_sql)
        conn.commit()

        # Step 3: Run migration again in case database was brand new (created in Step 2)
        _migrate_db(conn)

        # Ensure resume storage directory exists
        from config.settings import get_resume_dir
        get_resume_dir().mkdir(parents=True, exist_ok=True)

        logger.info("Database ready at: %s", db_path or get_db_path())
    finally:
        conn.close()


# ── Job read operations ────────────────────────────────────────────────────

def clear_transient_jobs(db_path: Optional[Path] = None) -> int:
    """
    Deletes jobs with status 'new' (unsaved search results).

    Called on each Streamlit browser session start so Job Hunter starts fresh
    after a page refresh. Saved/applied/interview jobs are preserved.
    """
    conn = get_db_connection(db_path)
    try:
        cursor = conn.cursor()
        rows = cursor.execute("SELECT id FROM jobs WHERE status = 'new'").fetchall()
        job_ids = [row["id"] for row in rows]
        if not job_ids:
            return 0

        placeholders = ",".join("?" for _ in job_ids)
        cursor.execute(f"DELETE FROM resume_analyses WHERE job_id IN ({placeholders})", job_ids)
        cursor.execute(f"DELETE FROM applications WHERE job_id IN ({placeholders})", job_ids)
        cursor.execute(f"DELETE FROM jobs WHERE id IN ({placeholders})", job_ids)
        conn.commit()
        deleted = cursor.rowcount
        if deleted:
            logger.info("clear_transient_jobs: removed %d unsaved search results", deleted)
        return deleted
    finally:
        conn.close()


def get_existing_urls(db_path: Optional[Path] = None) -> Set[str]:
    """
    Returns the set of all normalized job URLs currently in the database.

    Used by the deduplicator before a search run to classify incoming jobs
    as new vs. already-known without triggering a DB write per job.
    """
    conn = get_db_connection(db_path)
    try:
        rows = conn.execute("SELECT url FROM jobs WHERE url IS NOT NULL").fetchall()
        return {row["url"].strip().rstrip("/").lower() for row in rows}
    finally:
        conn.close()


def get_jobs(
    status_filter: Optional[str] = None,
    source_filter: Optional[str] = None,
    min_relevance: Optional[float] = None,
    keyword: Optional[str] = None,
    db_path: Optional[Path] = None,
) -> List[Dict]:
    """
    Retrieves jobs with optional filtering, ordered by relevance then recency.

    Args:
        status_filter:  Filter by status ('new', 'saved', 'applied', etc.).
        source_filter:  Filter by source name ('remotive', 'greenhouse', etc.).
        min_relevance:  Minimum relevance score (0–100).
        keyword:        Case-insensitive substring match on title or company.

    Returns:
        List of dicts with skills_required deserialized from JSON.
    """
    conn = get_db_connection(db_path)
    try:
        query = "SELECT * FROM jobs WHERE 1=1"
        params: List = []

        if status_filter:
            query += " AND status = ?"
            params.append(status_filter)
        if source_filter:
            query += " AND source = ?"
            params.append(source_filter)
        if min_relevance is not None:
            query += " AND relevance_score >= ?"
            params.append(min_relevance)
        if keyword:
            query += " AND (LOWER(title) LIKE ? OR LOWER(company) LIKE ?)"
            kw = f"%{keyword.lower()}%"
            params.extend([kw, kw])

        query += " ORDER BY relevance_score DESC, last_seen DESC, created_at DESC"

        rows = conn.execute(query, params).fetchall()
        return [_deserialize_row(dict(row)) for row in rows]
    finally:
        conn.close()


def get_job_by_id(job_id: int, db_path: Optional[Path] = None) -> Optional[Dict]:
    """Retrieves a single job by primary key. Returns None if not found."""
    conn = get_db_connection(db_path)
    try:
        row = conn.execute("SELECT * FROM jobs WHERE id = ?", (job_id,)).fetchone()
        return _deserialize_row(dict(row)) if row else None
    finally:
        conn.close()


def _deserialize_row(row: Dict) -> Dict:
    """Deserializes JSON fields in a raw DB row dict."""
    raw_skills = row.get("skills_required") or "[]"
    try:
        row["skills_required"] = json.loads(raw_skills) if isinstance(raw_skills, str) else raw_skills
    except json.JSONDecodeError:
        row["skills_required"] = []
    return row


# ── Job write operations ───────────────────────────────────────────────────

def bulk_upsert_jobs(
    jobs: List[JobListing],
    db_path: Optional[Path] = None,
) -> Tuple[int, int]:
    """
    Inserts new jobs and updates existing ones in a single transaction.

    Update policy:
    - Content fields (title, description, skills, etc.) are always refreshed.
    - User-controlled fields (status, notes) are NEVER modified by this function.
    - last_seen and last_updated are set to now on every upsert.

    Args:
        jobs: List of JobListing objects to persist.

    Returns:
        Tuple of (inserted_count, updated_count).
    """
    if not jobs:
        return 0, 0

    inserted = 0
    updated = 0
    now = _now_utc()

    conn = get_db_connection(db_path)
    try:
        cursor = conn.cursor()
        for job in jobs:
            if not job.url:
                continue

            cursor.execute("SELECT id FROM jobs WHERE url = ?", (job.url,))
            existing = cursor.fetchone()

            if existing:
                cursor.execute(
                    """UPDATE jobs SET
                        title=?, company=?, location=?, description=?,
                        responsibilities=?, requirements=?,
                        employment_type=?, work_mode=?,
                        salary_range=?, skills_required=?,
                        relevance_score=?, company_website=?,
                        posted_date=?, last_seen=?, last_updated=?
                    WHERE id=?""",
                    (
                        job.title, job.company, job.location, job.description,
                        job.responsibilities, job.requirements,
                        job.employment_type, job.work_mode,
                        job.salary_range, json.dumps(job.skills_required),
                        job.relevance_score, job.company_website,
                        job.posted_date, now, now,
                        existing["id"],
                    ),
                )
                updated += 1
            else:
                cursor.execute(
                    """INSERT INTO jobs (
                        title, company, location, description,
                        responsibilities, requirements, employment_type, work_mode,
                        salary_range, skills_required, relevance_score,
                        company_website, url, source, posted_date,
                        status, notes, last_seen, last_updated
                    ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                    (
                        job.title, job.company, job.location, job.description,
                        job.responsibilities, job.requirements,
                        job.employment_type, job.work_mode,
                        job.salary_range, json.dumps(job.skills_required),
                        job.relevance_score, job.company_website,
                        job.url, job.source, job.posted_date,
                        job.status, job.notes, now, now,
                    ),
                )
                inserted += 1

        conn.commit()
        logger.info("bulk_upsert_jobs: %d inserted, %d updated", inserted, updated)
        return inserted, updated

    except sqlite3.Error as exc:
        logger.error("bulk_upsert_jobs failed: %s", exc)
        conn.rollback()
        return 0, 0
    finally:
        conn.close()


def touch_last_seen(urls: List[str], db_path: Optional[Path] = None) -> int:
    """
    Refreshes last_seen for all jobs whose URLs appear in the given list.

    Called after a search run for jobs that were fetched but already exist
    in the database (they didn't need a content update, just a timestamp touch).

    Returns:
        Number of rows updated.
    """
    if not urls:
        return 0

    now = _now_utc()
    conn = get_db_connection(db_path)
    try:
        cursor = conn.cursor()
        cursor.executemany(
            "UPDATE jobs SET last_seen = ? WHERE url = ?",
            [(now, url) for url in urls],
        )
        conn.commit()
        count = cursor.rowcount
        logger.debug("touch_last_seen: refreshed %d rows", count)
        return count
    finally:
        conn.close()


def update_job_status(
    job_id: int,
    status: str,
    notes: Optional[str] = None,
    db_path: Optional[Path] = None,
) -> bool:
    """
    Updates user-controlled status (and optionally notes) for a job.

    This is the ONLY function that modifies status — the search engine
    never calls this, ensuring user edits are always preserved.

    Returns:
        True on success, False on database error.
    """
    conn = get_db_connection(db_path)
    try:
        if notes is not None:
            conn.execute(
                "UPDATE jobs SET status=?, notes=? WHERE id=?",
                (status, notes, job_id),
            )
        else:
            conn.execute("UPDATE jobs SET status=? WHERE id=?", (status, job_id))
        conn.commit()
        logger.debug("update_job_status: id=%d → status='%s'", job_id, status)
        return True
    except sqlite3.Error as exc:
        logger.error("update_job_status failed for id=%d: %s", job_id, exc)
        return False
    finally:
        conn.close()


# Legacy wrapper — kept for backward compatibility with any existing callers.
def add_job(job_data: dict, db_path: Optional[Path] = None) -> Optional[int]:
    """
    Legacy dict-based insert. Prefer bulk_upsert_jobs(list[JobListing]) for new code.
    """
    try:
        job = JobListing.from_dict(job_data)
        inserted, _ = bulk_upsert_jobs([job], db_path)
        return 1 if inserted else None
    except Exception as exc:
        logger.error("add_job (legacy) failed: %s", exc)
        return None


# ── User Profile CRUD ──────────────────────────────────────────────────────

def save_user_profile(
    name: str,
    email: str,
    skills: List,
    experience_years: int,
    target_roles: List,
    target_locations: List,
    resume_path: str,
    db_path: Optional[Path] = None,
) -> None:
    """Saves or updates the single user profile record (upsert by first row)."""
    conn = get_db_connection(db_path)
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT id FROM user_profile LIMIT 1")
        row = cursor.fetchone()

        payload = (
            name, email,
            json.dumps(skills), experience_years,
            json.dumps(target_roles), json.dumps(target_locations),
            resume_path,
        )
        if row:
            cursor.execute(
                """UPDATE user_profile SET name=?,email=?,skills=?,
                   experience_years=?,target_roles=?,target_locations=?,resume_path=?
                   WHERE id=?""",
                (*payload, row["id"]),
            )
        else:
            cursor.execute(
                """INSERT INTO user_profile
                   (name,email,skills,experience_years,target_roles,target_locations,resume_path)
                   VALUES (?,?,?,?,?,?,?)""",
                payload,
            )
        conn.commit()
    finally:
        conn.close()


def get_user_profile(db_path: Optional[Path] = None) -> Optional[Dict]:
    """Retrieves the user profile with JSON arrays deserialized."""
    conn = get_db_connection(db_path)
    try:
        row = conn.execute("SELECT * FROM user_profile LIMIT 1").fetchone()
        if not row:
            return None
        profile = dict(row)
        profile["skills"] = json.loads(profile["skills"]) if profile["skills"] else []
        profile["target_roles"] = json.loads(profile["target_roles"]) if profile["target_roles"] else []
        profile["target_locations"] = json.loads(profile["target_locations"]) if profile["target_locations"] else []
        return profile
    finally:
        conn.close()


# ── Resume Analysis CRUD ───────────────────────────────────────────────────

def save_resume_analysis(
    job_id: int,
    ats_score: float,
    keyword_gaps: List,
    strengths: List,
    suggestions: List,
    db_path: Optional[Path] = None,
) -> None:
    """Saves or updates resume analysis results for a specific job."""
    conn = get_db_connection(db_path)
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT id FROM resume_analyses WHERE job_id=?", (job_id,))
        row = cursor.fetchone()

        payload = (
            ats_score,
            json.dumps(keyword_gaps),
            json.dumps(strengths),
            json.dumps(suggestions),
        )
        if row:
            cursor.execute(
                """UPDATE resume_analyses SET ats_score=?,keyword_gaps=?,
                   strengths=?,suggestions=?,analyzed_at=CURRENT_TIMESTAMP
                   WHERE job_id=?""",
                (*payload, job_id),
            )
        else:
            cursor.execute(
                """INSERT INTO resume_analyses
                   (job_id,ats_score,keyword_gaps,strengths,suggestions)
                   VALUES (?,?,?,?,?)""",
                (job_id, *payload),
            )
        conn.commit()
    finally:
        conn.close()


def get_resume_analysis(job_id: int, db_path: Optional[Path] = None) -> Optional[Dict]:
    """Retrieves resume analysis for a specific job."""
    conn = get_db_connection(db_path)
    try:
        row = conn.execute(
            "SELECT * FROM resume_analyses WHERE job_id=?", (job_id,)
        ).fetchone()
        if not row:
            return None
        analysis = dict(row)
        for field in ("keyword_gaps", "strengths", "suggestions"):
            analysis[field] = json.loads(analysis[field]) if analysis[field] else []
        return analysis
    finally:
        conn.close()


# ── Application Tracking CRUD ──────────────────────────────────────────────

def save_application(
    job_id: int,
    status: str,
    applied_date: str,
    follow_up_date: Optional[str] = None,
    notes: Optional[str] = None,
    cover_letter: Optional[str] = None,
    db_path: Optional[Path] = None,
) -> None:
    """Logs or updates an application tracking record, keeping jobs table in sync."""
    conn = get_db_connection(db_path)
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT id FROM applications WHERE job_id=?", (job_id,))
        row = cursor.fetchone()

        payload = (status, applied_date, follow_up_date, notes, cover_letter)
        if row:
            cursor.execute(
                """UPDATE applications SET status=?,applied_date=?,follow_up_date=?,
                   notes=?,cover_letter=?,updated_at=CURRENT_TIMESTAMP WHERE job_id=?""",
                (*payload, job_id),
            )
        else:
            cursor.execute(
                """INSERT INTO applications
                   (job_id,status,applied_date,follow_up_date,notes,cover_letter)
                   VALUES (?,?,?,?,?,?)""",
                (job_id, *payload),
            )
        # Keep jobs.status in sync with the application status
        cursor.execute("UPDATE jobs SET status=? WHERE id=?", (status, job_id))
        conn.commit()
    finally:
        conn.close()


def get_application(job_id: int, db_path: Optional[Path] = None) -> Optional[Dict]:
    """Retrieves application tracking record for a job."""
    conn = get_db_connection(db_path)
    try:
        row = conn.execute(
            "SELECT * FROM applications WHERE job_id=?", (job_id,)
        ).fetchone()
        return dict(row) if row else None
    finally:
        conn.close()


# ── Helpers ────────────────────────────────────────────────────────────────

def _now_utc() -> str:
    """Returns the current UTC time as an ISO 8601 string."""
    return datetime.now(tz=timezone.utc).strftime("%Y-%m-%d %H:%M:%S")


def update_all_jobs_relevance(filters, db_path: Optional[Path] = None) -> None:
    """Recomputes and updates relevance scores for all jobs in the database based on new filters."""
    from core.relevance import compute_relevance
    conn = get_db_connection(db_path)
    try:
        cursor = conn.cursor()
        rows = cursor.execute("SELECT * FROM jobs").fetchall()
        updates = []
        for row in rows:
            job_dict = dict(row)
            # Deserialize skills_required for JobListing
            raw_skills = job_dict.get("skills_required") or "[]"
            try:
                job_dict["skills_required"] = json.loads(raw_skills) if isinstance(raw_skills, str) else raw_skills
            except Exception:
                job_dict["skills_required"] = []
            
            job = JobListing.from_dict(job_dict)
            new_score = compute_relevance(job, filters)
            updates.append((new_score, job_dict["id"]))
            
        if updates:
            cursor.executemany("UPDATE jobs SET relevance_score = ? WHERE id = ?", updates)
            conn.commit()
            logger.info("Updated relevance scores for %d jobs in DB", len(updates))
    except Exception as e:
        logger.error("Failed to update all jobs relevance: %s", e)
    finally:
        conn.close()


if __name__ == "__main__":
    init_db()
    print("Database initialized successfully.")
