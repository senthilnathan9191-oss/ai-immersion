from pathlib import Path
from typing import Dict, List
from pypdf import PdfReader
from pptx import Presentation


def _infer_topic(lines: List[str], fallback: str) -> str:
    for line in lines:
        cleaned = line.strip().lstrip("•-*0123456789.) ").strip()
        if not cleaned:
            continue
        if cleaned.lower().startswith("topic:"):
            return cleaned.split(":", 1)[1].strip()[:80] or fallback
        if 4 <= len(cleaned) <= 75:
            return cleaned
    return fallback


def parse_note_file(file_path: Path) -> List[Dict]:
    """Extract per-page (PDF) or per-slide (PPTX) text and topic labels."""
    suffix = file_path.suffix.lower()
    chunks: List[Dict] = []

    if suffix == ".pdf":
        reader = PdfReader(str(file_path))
        for page_num, page in enumerate(reader.pages, start=1):
            raw = (page.extract_text() or "").strip()
            if not raw:
                continue
            lines = [ln.strip() for ln in raw.splitlines() if ln.strip()]
            topic = _infer_topic(lines, f"Page {page_num} Concepts")
            chunks.append(
                {
                    "page_or_slide": page_num,
                    "unit_label": "Page",
                    "topic": topic,
                    "text": "\n".join(lines),
                }
            )
    elif suffix == ".pptx":
        prs = Presentation(str(file_path))
        for slide_num, slide in enumerate(prs.slides, start=1):
            texts: List[str] = []
            title_text = ""
            if slide.shapes.title and slide.shapes.title.text:
                title_text = slide.shapes.title.text.strip()
            for shape in slide.shapes:
                if shape.has_text_frame:
                    for para in shape.text_frame.paragraphs:
                        t = para.text.strip()
                        if t:
                            texts.append(t)
                if shape.has_table:
                    for row in shape.table.rows:
                        row_vals = [cell.text.strip() for cell in row.cells if cell.text.strip()]
                        if row_vals:
                            texts.append(" | ".join(row_vals))
            if not texts:
                continue
            topic = title_text if title_text else _infer_topic(texts, f"Slide {slide_num} Concepts")
            if topic.lower().startswith("topic:"):
                topic = topic.split(":", 1)[1].strip()
            chunks.append(
                {
                    "page_or_slide": slide_num,
                    "unit_label": "Slide",
                    "topic": topic[:80],
                    "text": "\n".join(texts),
                }
            )
    else:
        raise ValueError("Unsupported file format. Please upload a .pdf or .pptx file.")

    return chunks
