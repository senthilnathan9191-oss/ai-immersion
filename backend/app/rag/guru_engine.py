import re
from datetime import datetime, timezone
from typing import Dict, List, Optional
from app.config import RAG_SIMILARITY_THRESHOLD
from app.database import db_session
from app.llm_client import active_llm_mode, generate_text
from app.rag.indexer import search_notes

NOT_FOUND_MESSAGE = "Not found in the notes"

STOPWORDS = {
    "what", "is", "are", "the", "a", "an", "in", "of", "to", "for", "and", "or",
    "how", "why", "when", "where", "explain", "tell", "me", "about", "please",
    "can", "you", "does", "do", "with", "on", "from", "by", "define", "give",
}


def _has_meaningful_overlap(question: str, chunk_text: str, topic: str, subject: str) -> bool:
    tokens = [
        t for t in re.findall(r"[a-z0-9]+", question.lower())
        if len(t) >= 3 and t not in STOPWORDS
    ]
    if not tokens:
        return True
    haystack = f"{subject} {topic} {chunk_text}".lower()
    return any(tok in haystack for tok in tokens)


def _log_anonymous_topic(subject: str, topic: str) -> None:
    """
    Privacy rule: log ONLY subject, topic, and current week label.
    NEVER store student identity or raw question text.
    """
    now = datetime.now(timezone.utc)
    week_label = "Week 4"
    with db_session() as conn:
        conn.execute(
            """
            INSERT INTO anonymous_confusion_logs (subject, topic, week_label, created_at)
            VALUES (?, ?, ?, ?)
            """,
            (subject, topic, week_label, now.isoformat()),
        )


def _build_mock_grounded_answer(matches: List[tuple]) -> str:
    top_score, top = matches[0]
    unit = "Slide" if top["file_type"] == "pptx" else "Page"
    lines = [
        f"From your faculty notes on **{top['topic']}** ({top['filename']}, {unit} {top['page_or_slide']}):",
        "",
    ]
    body_lines = [ln.strip() for ln in top["text"].splitlines() if ln.strip()]
    # Skip redundant title line if repeated
    if body_lines and body_lines[0].lower().rstrip(":") == top["topic"].lower().rstrip(":"):
        body_lines = body_lines[1:]
    for ln in body_lines[:6]:
        lines.append(f"• {ln}")

    if len(matches) > 1 and matches[1][0] >= RAG_SIMILARITY_THRESHOLD:
        _, second = matches[1]
        unit2 = "Slide" if second["file_type"] == "pptx" else "Page"
        lines.append("")
        lines.append(
            f"Related note reference: **{second['topic']}** ({second['filename']}, {unit2} {second['page_or_slide']})."
        )

    lines.append("")
    lines.append(f"Citation: [{top['filename']} — {unit} {top['page_or_slide']}]")
    return "\n".join(lines)


def answer_student_doubt(question: str, subject: Optional[str] = None) -> Dict:
    """
    Answer strictly from faculty notes, always citing Slide/Page.
    Returns exact 'Not found in the notes' if unsupported.
    """
    cleaned = question.strip()
    if not cleaned:
        return {
            "answer": NOT_FOUND_MESSAGE,
            "found": False,
            "citations": [],
            "topic": None,
            "llm_mode": active_llm_mode(),
        }

    matches = search_notes(cleaned, subject=subject, top_k=3)
    if not matches:
        return {
            "answer": NOT_FOUND_MESSAGE,
            "found": False,
            "citations": [],
            "topic": None,
            "llm_mode": active_llm_mode(),
        }

    best_score, best_chunk = matches[0]
    if best_score < RAG_SIMILARITY_THRESHOLD or not _has_meaningful_overlap(
        cleaned, best_chunk["text"], best_chunk["topic"], best_chunk["subject"]
    ):
        return {
            "answer": NOT_FOUND_MESSAGE,
            "found": False,
            "citations": [],
            "topic": None,
            "llm_mode": active_llm_mode(),
        }

    relevant_matches = [
        (sc, ch) for sc, ch in matches if sc >= max(RAG_SIMILARITY_THRESHOLD - 0.05, 0.28)
    ][:2]

    citations = []
    context_blocks = []
    for _, ch in relevant_matches:
        unit = "Slide" if ch["file_type"] == "pptx" else "Page"
        cite = f"{ch['filename']} ({unit} {ch['page_or_slide']})"
        citations.append(
            {
                "subject": ch["subject"],
                "filename": ch["filename"],
                "unit": unit,
                "number": ch["page_or_slide"],
                "topic": ch["topic"],
                "label": cite,
            }
        )
        context_blocks.append(f"[{cite} | Topic: {ch['topic']}]\n{ch['text']}")

    system_prompt = (
        "You are NalVazhi Guru, a helpful tutor for Rathinam College students. "
        "You MUST answer ONLY using the provided faculty note excerpts and follow the exact method shown in the notes. "
        "Always cite the filename and Slide/Page number in your answer. "
        f"If the answer is not explicitly supported by the provided notes, reply with the exact text: {NOT_FOUND_MESSAGE}"
    )
    user_prompt = (
        f"Faculty Notes Excerpts:\n\n" + "\n\n---\n\n".join(context_blocks)
        + f"\n\nStudent Question: {cleaned}\n\nProvide a clear step-by-step explanation strictly from the notes above with Slide/Page citations."
    )

    llm_answer = generate_text(system_prompt, user_prompt)
    if llm_answer:
        if NOT_FOUND_MESSAGE.lower() in llm_answer.lower() and len(llm_answer) < 50:
            return {
                "answer": NOT_FOUND_MESSAGE,
                "found": False,
                "citations": [],
                "topic": None,
                "llm_mode": active_llm_mode(),
            }
        answer_text = llm_answer
    else:
        answer_text = _build_mock_grounded_answer(relevant_matches)

    # Log ONLY topic & subject anonymously (never student identity or question text)
    _log_anonymous_topic(best_chunk["subject"], best_chunk["topic"])

    return {
        "answer": answer_text,
        "found": True,
        "citations": citations,
        "topic": best_chunk["topic"],
        "subject": best_chunk["subject"],
        "llm_mode": active_llm_mode(),
    }
