import json
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from app.auth import require_roles
from app.database import db_session
from app.ml.radar_model import TIER_LABELS, TIER_ORDER

router = APIRouter(prefix="/api/radar", tags=["radar"])


class ActionCreateRequest(BaseModel):
    action_text: str


class ActionOutcomeRequest(BaseModel):
    outcome: str


def _serialize_student_summary(row: dict) -> dict:
    reasons = json.loads(row["shap_reasons_json"] or "[]")
    att_series = [row[f"att_w{i}"] for i in range(1, 9)]
    return {
        "id": row["id"],
        "roll_no": row["roll_no"],
        "name": row["name"],
        "semester": row["semester"],
        "predicted_tier": row["predicted_tier"],
        "tier_label": TIER_LABELS.get(row["predicted_tier"], row["predicted_tier"]),
        "priority_score": row["priority_score"],
        "latest_attendance": row["att_w8"],
        "attendance_4w_ago": row["att_w4"],
        "attendance_series": att_series,
        "test1_marks": row["test1_marks"],
        "test2_marks": row["test2_marks"],
        "test3_marks": row["test3_marks"],
        "missed_submissions": row["missed_submissions"],
        "late_submissions": row["late_submissions"],
        "previous_arrears": row["previous_arrears"],
        "weeks_to_notice": row["weeks_to_notice"],
        "top_reasons": reasons,
        "summary_reason": " ".join(r["text"] for r in reasons[:3]),
    }


@router.get("/students")
def list_my_students(current_user: dict = Depends(require_roles(["mentor"]))):
    """Return ONLY the logged-in mentor's assigned students, sorted by support priority."""
    with db_session() as conn:
        rows = [
            dict(r)
            for r in conn.execute(
                "SELECT * FROM students WHERE mentor_id = ?",
                (current_user["id"],),
            ).fetchall()
        ]
        action_counts = {
            r["student_id"]: r["cnt"]
            for r in conn.execute(
                """
                SELECT student_id, COUNT(*) AS cnt
                FROM mentor_actions
                WHERE mentor_id = ?
                GROUP BY student_id
                """,
                (current_user["id"],),
            ).fetchall()
        }

    serialized = []
    for row in rows:
        item = _serialize_student_summary(row)
        item["action_count"] = action_counts.get(row["id"], 0)
        serialized.append(item)

    serialized.sort(
        key=lambda s: (TIER_ORDER.get(s["predicted_tier"], 9), -s["priority_score"])
    )

    return {
        "mentor_name": current_user["full_name"],
        "note": "Flags mean 'worth a conversation', not a verdict.",
        "students": serialized,
    }


@router.get("/charts")
def get_radar_charts(current_user: dict = Depends(require_roles(["mentor"]))):
    """Return institutional demo charts + mentor's weeks-to-notice metric."""
    with db_session() as conn:
        sem_rows = [
            dict(r)
            for r in conn.execute(
                "SELECT semester, avg_arrears_baseline, avg_arrears_with_early_support FROM semester_arrears_demo ORDER BY id"
            ).fetchall()
        ]
        student_rows = [
            dict(r)
            for r in conn.execute(
                "SELECT name, roll_no, predicted_tier, weeks_to_notice FROM students WHERE mentor_id = ?",
                (current_user["id"],),
            ).fetchall()
        ]

    flagged_weeks = [
        {
            "label": r["name"].split()[0],
            "roll_no": r["roll_no"],
            "with_radar_weeks": r["weeks_to_notice"],
            "traditional_weeks": 5.5,
        }
        for r in student_rows
        if r["predicted_tier"] in ("Needs Support", "Medium")
    ][:8]

    return {
        "demo_disclaimer": "Demo institutional data shown for illustration; replaceable with live college ERP records later.",
        "arrears_per_semester": sem_rows,
        "weeks_to_notice": flagged_weeks,
    }


def _get_owned_student_or_403(student_id: int, mentor_id: int) -> dict:
    with db_session() as conn:
        student = conn.execute(
            "SELECT * FROM students WHERE id = ?", (student_id,)
        ).fetchone()
    if not student:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Student not found")
    if student["mentor_id"] != mentor_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: you can only view students assigned to you.",
        )
    return dict(student)


@router.get("/students/{student_id}")
def get_student_detail(
    student_id: int,
    current_user: dict = Depends(require_roles(["mentor"])),
):
    """Return full SHAP reasons, weekly trend, and mentor action log for an owned student."""
    student = _get_owned_student_or_403(student_id, current_user["id"])

    with db_session() as conn:
        actions = [
            dict(r)
            for r in conn.execute(
                """
                SELECT id, action_text, outcome, created_at, updated_at
                FROM mentor_actions
                WHERE student_id = ? AND mentor_id = ?
                ORDER BY created_at DESC
                """,
                (student_id, current_user["id"]),
            ).fetchall()
        ]

    detail = _serialize_student_summary(student)
    detail["note"] = "Flags mean 'worth a conversation', not a verdict."
    detail["actions"] = actions
    return detail


@router.post("/students/{student_id}/actions", status_code=status.HTTP_201_CREATED)
def add_mentor_action(
    student_id: int,
    body: ActionCreateRequest,
    current_user: dict = Depends(require_roles(["mentor"])),
):
    _get_owned_student_or_403(student_id, current_user["id"])
    text = body.action_text.strip()
    if not text:
        raise HTTPException(status_code=400, detail="Action text cannot be empty")

    now = datetime.now(timezone.utc).isoformat()
    with db_session() as conn:
        cur = conn.execute(
            """
            INSERT INTO mentor_actions (student_id, mentor_id, action_text, outcome, created_at, updated_at)
            VALUES (?, ?, ?, 'Pending', ?, ?)
            """,
            (student_id, current_user["id"], text, now, now),
        )
        action_id = cur.lastrowid

    return {
        "id": action_id,
        "action_text": text,
        "outcome": "Pending",
        "created_at": now,
        "updated_at": now,
    }


@router.patch("/actions/{action_id}")
def update_action_outcome(
    action_id: int,
    body: ActionOutcomeRequest,
    current_user: dict = Depends(require_roles(["mentor"])),
):
    allowed_outcomes = {"Pending", "Improving", "Follow-up Needed", "Resolved"}
    if body.outcome not in allowed_outcomes:
        raise HTTPException(status_code=400, detail=f"Outcome must be one of {sorted(allowed_outcomes)}")

    with db_session() as conn:
        row = conn.execute(
            "SELECT * FROM mentor_actions WHERE id = ?", (action_id,)
        ).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Action not found")
        if row["mentor_id"] != current_user["id"]:
            raise HTTPException(status_code=403, detail="Access denied")

        now = datetime.now(timezone.utc).isoformat()
        conn.execute(
            "UPDATE mentor_actions SET outcome = ?, updated_at = ? WHERE id = ?",
            (body.outcome, now, action_id),
        )
    return {"id": action_id, "outcome": body.outcome, "updated_at": now}
