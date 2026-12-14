from fastapi import APIRouter, Depends
from pydantic import BaseModel
from app.assistants.assistant_engine import run_faculty_assistant, run_mentor_assistant
from app.auth import require_roles

router = APIRouter(prefix="/api/assistants", tags=["assistants"])


class AssistantQuestion(BaseModel):
    question: str


@router.post("/mentor")
def mentor_assistant(
    body: AssistantQuestion,
    current_user: dict = Depends(require_roles(["mentor"])),
):
    return run_mentor_assistant(current_user, body.question)


@router.post("/faculty")
def faculty_assistant(
    body: AssistantQuestion,
    current_user: dict = Depends(require_roles(["faculty"])),
):
    return run_faculty_assistant(current_user, body.question)
