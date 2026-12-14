from threading import Lock
from typing import Dict, List, Optional, Tuple
import faiss
import numpy as np
from sentence_transformers import SentenceTransformer

faiss.omp_set_num_threads(1)
from app.config import BASE_DIR, EMBEDDING_MODEL
from app.database import db_session

_model_lock = Lock()
_embedder: Optional[SentenceTransformer] = None
_index_lock = Lock()
_faiss_index: Optional[faiss.IndexFlatIP] = None
_chunk_metadata: List[Dict] = []


def get_embedder() -> SentenceTransformer:
    global _embedder
    with _model_lock:
        if _embedder is None:
            local_model_dir = BASE_DIR / "data" / "models" / EMBEDDING_MODEL
            model_source = str(local_model_dir) if local_model_dir.exists() else EMBEDDING_MODEL
            _embedder = SentenceTransformer(model_source)
    return _embedder


def rebuild_index() -> int:
    """Rebuild in-memory FAISS cosine-similarity index from all stored note_chunks."""
    global _faiss_index, _chunk_metadata
    with db_session() as conn:
        rows = [
            dict(r)
            for r in conn.execute(
                """
                SELECT nc.id, nc.note_id, nc.subject, nc.page_or_slide, nc.topic, nc.text,
                       n.filename, n.file_type
                FROM note_chunks nc
                JOIN notes n ON n.id = nc.note_id
                ORDER BY nc.id
                """
            ).fetchall()
        ]

    with _index_lock:
        if not rows:
            _faiss_index = None
            _chunk_metadata = []
            return 0

        embedder = get_embedder()
        texts = [f"{r['subject']} | {r['topic']}\n{r['text']}" for r in rows]
        embeddings = embedder.encode(texts, normalize_embeddings=True, show_progress_bar=False)
        vectors = np.asarray(embeddings, dtype="float32")
        index = faiss.IndexFlatIP(vectors.shape[1])
        index.add(vectors)

        _faiss_index = index
        _chunk_metadata = rows

    return len(rows)


def search_notes(
    query: str,
    subject: Optional[str] = None,
    top_k: int = 3,
) -> List[Tuple[float, Dict]]:
    """Return top matching chunks with cosine similarity scores."""
    with _index_lock:
        if _faiss_index is None or not _chunk_metadata:
            return []
        index = _faiss_index
        metadata = _chunk_metadata

    embedder = get_embedder()
    q_vec = embedder.encode([query], normalize_embeddings=True, show_progress_bar=False)
    q_vec = np.asarray(q_vec, dtype="float32")

    k = min(len(metadata), max(top_k * 5, 10))
    scores, indices = index.search(q_vec, k)

    results: List[Tuple[float, Dict]] = []
    for score, idx in zip(scores[0], indices[0]):
        if idx < 0 or idx >= len(metadata):
            continue
        chunk = metadata[idx]
        if subject and subject != "All" and chunk["subject"].lower() != subject.lower():
            continue
        results.append((float(score), chunk))
        if len(results) >= top_k:
            break

    return results
