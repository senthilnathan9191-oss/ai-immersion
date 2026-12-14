from datetime import datetime, timezone
from pathlib import Path
from typing import Optional
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from pydantic import BaseModel
from app.auth import require_roles
from app.config import UPLOAD_DIR
from app.database import db_session
from app.rag.guru_engine import answer_student_doubt
from app.rag.indexer import rebuild_index
from app.rag.parser import parse_note_file

router = APIRouter(prefix="/api/guru", tags=["guru"])


class AskRequest(BaseModel):
    question: str
    subject: Optional[str] = None


@router.get("/subjects")
def list_subjects(current_user: dict = Depends(require_roles(["student", "faculty", "mentor"]))):
    with db_session() as conn:
        subjects = [
            r["subject"]
            for r in conn.execute(
                "SELECT DISTINCT subject FROM notes ORDER BY subject"
            ).fetchall()
        ]
    return {"subjects": subjects}


@router.get("/notes")
def list_notes(current_user: dict = Depends(require_roles(["student", "faculty"]))):
    with db_session() as conn:
        rows = [
            dict(r)
            for r in conn.execute(
                """
                SELECT n.id, n.subject, n.filename, n.file_type, n.total_pages_or_slides, n.created_at,
                       u.full_name AS uploaded_by_name
                FROM notes n
                JOIN users u ON u.id = n.uploaded_by
                ORDER BY n.created_at DESC
                """
            ).fetchall()
        ]
        topics_by_note = {}
        for tr in conn.execute("SELECT note_id, page_or_slide, topic FROM note_chunks ORDER BY page_or_slide").fetchall():
            topics_by_note.setdefault(tr["note_id"], []).append(
                {"page_or_slide": tr["page_or_slide"], "topic": tr["topic"]}
            )
    for row in rows:
        row["topics"] = topics_by_note.get(row["id"], [])
    return {"notes": rows}


@router.post("/upload")
async def upload_note(
    subject: str = Form(...),
    file: UploadFile = File(...),
    current_user: dict = Depends(require_roles(["faculty"])),
):
    subj = subject.strip()
    if not subj:
        raise HTTPException(status_code=400, detail="Subject name is required")

    filename = Path(file.filename or "notes.pdf").name
    suffix = Path(filename).suffix.lower()
    if suffix not in (".pdf", ".pptx"):
        raise HTTPException(
            status_code=400,
            detail="Only .pdf and .pptx files are supported.",
        )

    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    safe_name = f"{int(datetime.now(timezone.utc).timestamp())}_{filename}"
    dest = UPLOAD_DIR / safe_name
    content = await file.read()
    dest.write_bytes(content)

    try:
        chunks = parse_note_file(dest)
    except Exception as exc:
        dest.unlink(missing_ok=True)
        raise HTTPException(status_code=400, detail=f"Could not parse file: {exc}")

    if not chunks:
        dest.unlink(missing_ok=True)
        raise HTTPException(status_code=400, detail="No readable text found in the uploaded file.")

    now = datetime.now(timezone.utc).isoformat()
    with db_session() as conn:
        cur = conn.execute(
            """
            INSERT INTO notes (subject, filename, file_type, file_path, uploaded_by, total_pages_or_slides, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (subj, filename, suffix.lstrip("."), str(dest), current_user["id"], len(chunks), now),
        )
        note_id = cur.lastrowid
        for ch in chunks:
            conn.execute(
                """
                INSERT INTO note_chunks (note_id, subject, page_or_slide, topic, text, faiss_idx)
                VALUES (?, ?, ?, ?, ?, NULL)
                """,
                (note_id, subj, ch["page_or_slide"], ch["topic"], ch["text"]),
            )

    total_indexed = rebuild_index()
    return {
        "note_id": note_id,
        "subject": subj,
        "filename": filename,
        "chunks_indexed": len(chunks),
        "total_index_chunks": total_indexed,
    }


@router.post("/ask")
def ask_guru(
    body: AskRequest,
    current_user: dict = Depends(require_roles(["student"])),
):
    """
    Answer a student's doubt strictly from faculty notes.
    Student identity is used ONLY for auth and is NEVER logged or stored with the doubt.
    """
    if not current_user.get("privacy_acknowledged"):
        raise HTTPException(
            status_code=403,
            detail="Please acknowledge the Privacy Notice before using NalVazhi Guru.",
        )
    return answer_student_doubt(body.question, subject=body.subject)
