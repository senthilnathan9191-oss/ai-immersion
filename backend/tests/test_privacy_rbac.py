import os
import tempfile
from pathlib import Path
import pytest

os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("MKL_NUM_THREADS", "1")
os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")

from fastapi.testclient import TestClient

# Use an isolated temporary SQLite DB for tests
_TMP_DIR = tempfile.TemporaryDirectory()
os.environ["NALVAZHI_DB_PATH"] = str(Path(_TMP_DIR.name) / "test_nalvazhi.db")
os.environ["NALVAZHI_UPLOAD_DIR"] = str(Path(_TMP_DIR.name) / "uploads")
os.environ["LLM_PROVIDER"] = "mock"

from app.database import db_session  # noqa: E402
from app.main import app, bootstrap_application  # noqa: E402
from app.ml.radar_model import FEATURE_NAMES  # noqa: E402


@pytest.fixture(scope="module")
def client():
    bootstrap_application(skip_rag_index=True)
    with TestClient(app) as test_client:
        yield test_client


def _login(client: TestClient, username: str, password: str = "demo123") -> str:
    resp = client.post("/api/auth/login", json={"username": username, "password": password})
    assert resp.status_code == 200, resp.text
    return resp.json()["access_token"]


def _headers(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def test_mentor_sees_only_own_15_students_and_cannot_access_other_mentors(client: TestClient):
    m1_token = _login(client, "mentor1")
    m2_token = _login(client, "mentor2")

    r1 = client.get("/api/radar/students", headers=_headers(m1_token))
    r2 = client.get("/api/radar/students", headers=_headers(m2_token))
    assert r1.status_code == 200
    assert r2.status_code == 200

    s1 = r1.json()["students"]
    s2 = r2.json()["students"]
    assert len(s1) == 15
    assert len(s2) == 15

    ids1 = {s["id"] for s in s1}
    ids2 = {s["id"] for s in s2}
    assert ids1.isdisjoint(ids2)

    # Mentor 1 MUST get 403 when trying to read Mentor 2's student detail
    other_student_id = s2[0]["id"]
    detail_resp = client.get(f"/api/radar/students/{other_student_id}", headers=_headers(m1_token))
    assert detail_resp.status_code == 403

    # Mentor 1 MUST get 403 when trying to log an action on Mentor 2's student
    action_resp = client.post(
        f"/api/radar/students/{other_student_id}/actions",
        json={"action_text": "Unauthorized check"},
        headers=_headers(m1_token),
    )
    assert action_resp.status_code == 403


def test_role_based_access_control_across_roles(client: TestClient):
    s_token = _login(client, "student1")
    m_token = _login(client, "mentor1")
    f_token = _login(client, "faculty1")

    # Student & Faculty cannot view Radar student list
    assert client.get("/api/radar/students", headers=_headers(s_token)).status_code == 403
    assert client.get("/api/radar/students", headers=_headers(f_token)).status_code == 403

    # Student & Mentor cannot view Faculty heatmap or upload notes
    assert client.get("/api/heatmap", headers=_headers(s_token)).status_code == 403
    assert client.get("/api/heatmap", headers=_headers(m_token)).status_code == 403

    # Cross-assistant isolation
    assert client.post(
        "/api/assistants/mentor", json={"question": "Who needs support?"}, headers=_headers(f_token)
    ).status_code == 403
    assert client.post(
        "/api/assistants/faculty", json={"question": "Explain heatmap"}, headers=_headers(m_token)
    ).status_code == 403


def test_risk_model_excludes_demographics_and_chat_features():
    forbidden = {"gender", "caste", "religion", "family_income", "income", "chat_count", "doubts"}
    assert forbidden.isdisjoint(set(FEATURE_NAMES))

    with db_session() as conn:
        cols = {
            r["name"].lower()
            for r in conn.execute("PRAGMA table_info(students)").fetchall()
        }
    assert forbidden.isdisjoint(cols)


def test_confusion_logs_are_strictly_anonymous():
    with db_session() as conn:
        cols = {
            r["name"].lower()
            for r in conn.execute("PRAGMA table_info(anonymous_confusion_logs)").fetchall()
        }
    assert cols == {"id", "subject", "topic", "week_label", "created_at"}
    assert "student_id" not in cols
    assert "user_id" not in cols
    assert "question" not in cols


def test_student_privacy_acknowledgement_gate(client: TestClient):
    s_token = _login(client, "student1")
    # Before acknowledging privacy, Guru chat is blocked
    blocked = client.post(
        "/api/guru/ask",
        json={"question": "Explain AVL tree rotations", "subject": "Data Structures"},
        headers=_headers(s_token),
    )
    assert blocked.status_code == 403

    # Acknowledge privacy
    ack = client.post("/api/auth/acknowledge-privacy", headers=_headers(s_token))
    assert ack.status_code == 200
    assert ack.json()["privacy_acknowledged"] is True

    # In-notes query should cite Slide and log only anonymous topic
    with db_session() as conn:
        before_logs = conn.execute("SELECT COUNT(*) FROM anonymous_confusion_logs").fetchone()[0]

    in_notes = client.post(
        "/api/guru/ask",
        json={"question": "How do AVL tree rotations and balance factor work?", "subject": "Data Structures"},
        headers=_headers(s_token),
    )
    assert in_notes.status_code == 200
    body = in_notes.json()
    assert body["found"] is True
    assert "Slide" in body["answer"]

    with db_session() as conn:
        after_logs = conn.execute("SELECT COUNT(*) FROM anonymous_confusion_logs").fetchone()[0]
    assert after_logs == before_logs + 1

    # Out-of-notes query MUST return exact "Not found in the notes"
    out_notes = client.post(
        "/api/guru/ask",
        json={"question": "Who won the cricket world cup in 2011?", "subject": "Data Structures"},
        headers=_headers(s_token),
    )
    assert out_notes.status_code == 200
    assert out_notes.json()["answer"] == "Not found in the notes"
    assert out_notes.json()["found"] is False


def test_mentor_assistant_scoped_only_to_own_students(client: TestClient):
    m1_token = _login(client, "mentor1")
    resp = client.post(
        "/api/assistants/mentor",
        json={"question": "Why was Priya flagged?"},
        headers=_headers(m1_token),
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["student_scope_count"] == 15
    assert "Priya" in data["answer"]

    # Asking mentor1's assistant about mentor2's student (Aravind 23CS016) must not leak Aravind's data
    leak_check = client.post(
        "/api/assistants/mentor",
        json={"question": "Why was Aravind flagged?"},
        headers=_headers(m1_token),
    )
    assert leak_check.status_code == 200
    assert "23CS016" not in leak_check.json()["answer"]
