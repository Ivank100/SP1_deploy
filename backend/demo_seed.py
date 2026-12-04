"""This file seeds the public demo: two demo accounts, a demo course and its lectures.
It runs in the background when the API starts with DEMO_MODE=true and only adds what
is missing, so restarts are cheap. Demo lecture files are restored to disk on every
start because free hosts wipe the disk when the server restarts."""


from __future__ import annotations

import re
import shutil
import threading
import time
from pathlib import Path

from .api import guards
from .core.auth import hash_password
from .core.config import DEMO_MODE, DEMO_PASSWORD, UPLOAD_DIR
from .db.connection import get_conn
from .db.courses import assign_instructor_to_course, create_course
from .db.schema import init_schema
from .db.users import add_user_to_course
from .ingestion.indexer import ingest_pdf

DEMO_DIR = Path(__file__).resolve().parent.parent / "demo" / "lectures"
DEMO_COURSE_NAME = "Demo: Intro to Retrieval-Augmented Generation"
DEMO_COURSE_DESCRIPTION = "A sample course for trying CoursePro. Read-only: ask questions, make summaries and flashcards."
DEMO_INSTRUCTOR_EMAIL = "demo.instructor@coursepro.app"
DEMO_STUDENT_EMAIL = "demo.student@coursepro.app"


def _ensure_user(email: str, role: str) -> int:
    password_hash = hash_password(DEMO_PASSWORD)
    with get_conn() as conn, conn.cursor() as cur:
        cur.execute("SELECT id FROM users WHERE email = %s", (email,))
        row = cur.fetchone()
        if row:
            # Keep the password in step with DEMO_PASSWORD.
            cur.execute("UPDATE users SET password_hash = %s, role = %s WHERE id = %s", (password_hash, role, row[0]))
            conn.commit()
            return row[0]
        cur.execute(
            "INSERT INTO users (email, password_hash, role) VALUES (%s, %s, %s) RETURNING id",
            (email, password_hash, role),
        )
        user_id = cur.fetchone()[0]
        conn.commit()
        return user_id


def _ensure_course(instructor_id: int, student_id: int) -> int:
    with get_conn() as conn, conn.cursor() as cur:
        cur.execute("SELECT id FROM courses WHERE name = %s ORDER BY id LIMIT 1", (DEMO_COURSE_NAME,))
        row = cur.fetchone()
    course_id = row[0] if row else create_course(DEMO_COURSE_NAME, DEMO_COURSE_DESCRIPTION, created_by=instructor_id)
    assign_instructor_to_course(course_id, instructor_id, instructor_id)
    add_user_to_course(instructor_id, course_id, "instructor")
    add_user_to_course(student_id, course_id, "student")
    return course_id


def _ensure_lecture(pdf: Path, course_id: int, instructor_id: int) -> int | None:
    # URL-safe file name, since the frontend links to the file path directly.
    safe_name = re.sub(r"[^a-z0-9.]+", "-", pdf.name.lower()).strip("-")
    stored = Path(UPLOAD_DIR) / "demo" / safe_name
    stored.parent.mkdir(parents=True, exist_ok=True)
    if not stored.exists():
        shutil.copy2(pdf, stored)

    with get_conn() as conn, conn.cursor() as cur:
        cur.execute(
            "SELECT id, status FROM lectures WHERE course_id = %s AND original_name = %s ORDER BY id LIMIT 1",
            (course_id, pdf.name),
        )
        row = cur.fetchone()
    if row and row[1] == "completed":
        lecture_id = row[0]
    else:
        if row:  # a failed or half-finished earlier attempt
            with get_conn() as conn, conn.cursor() as cur:
                cur.execute("DELETE FROM lectures WHERE id = %s", (row[0],))
                conn.commit()
        lecture_id = ingest_pdf(str(pdf), original_name=pdf.name, course_id=course_id, created_by=instructor_id)
        if lecture_id is None:
            return None

    # Point the lecture at the stable demo copy (ingest saved a random-named copy).
    with get_conn() as conn, conn.cursor() as cur:
        cur.execute("SELECT file_path FROM lectures WHERE id = %s", (lecture_id,))
        old_path = cur.fetchone()[0]
        if old_path != str(stored):
            cur.execute("UPDATE lectures SET file_path = %s WHERE id = %s", (str(stored), lecture_id))
            conn.commit()
            if old_path and Path(old_path).exists() and Path(old_path).parent != stored.parent:
                Path(old_path).unlink(missing_ok=True)
    return lecture_id


def seed_demo() -> None:
    init_schema()
    instructor_id = _ensure_user(DEMO_INSTRUCTOR_EMAIL, "instructor")
    student_id = _ensure_user(DEMO_STUDENT_EMAIL, "student")
    course_id = _ensure_course(instructor_id, student_id)
    guards.protected_course_ids.add(course_id)

    for pdf in sorted(DEMO_DIR.glob("*.pdf")):
        lecture_id = _ensure_lecture(pdf, course_id, instructor_id)
        if lecture_id is not None:
            guards.protected_lecture_ids.add(lecture_id)
    print(f"[DEMO] Ready: course {course_id}, lectures {sorted(guards.protected_lecture_ids)}", flush=True)


def _seed_with_retries() -> None:
    # The free database may still be waking up, so retry for a few minutes.
    for attempt in range(1, 7):
        try:
            seed_demo()
            return
        except Exception as exc:  # noqa: BLE001 - log and retry whatever went wrong
            print(f"[DEMO] Seeding failed (attempt {attempt}): {exc}", flush=True)
            time.sleep(min(60, 10 * attempt))
    print("[DEMO] Giving up on seeding; the API keeps running without demo data.", flush=True)


def start_demo_seeding() -> None:
    if DEMO_MODE:
        threading.Thread(target=_seed_with_retries, name="demo-seed", daemon=True).start()
