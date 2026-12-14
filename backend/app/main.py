import os

os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("MKL_NUM_THREADS", "1")
os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")

from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.database import init_db
from app.llm_client import active_llm_mode
from app.ml.radar_model import train_and_score_students
from app.rag.indexer import rebuild_index
from app.rag.sample_notes_generator import seed_sample_notes_and_heatmap
from app.routers import (
    assistant_router,
    auth_router,
    guru_router,
    heatmap_router,
    radar_router,
)
from app.seed import seed_database


def bootstrap_application(skip_rag_index: bool = False) -> dict:
    init_db()
    seed_database()
    _, ml_summary = train_and_score_students()
    seed_sample_notes_and_heatmap()
    indexed_chunks = 0 if skip_rag_index else rebuild_index()
    return {
        "ml_summary": ml_summary,
        "indexed_chunks": indexed_chunks,
        "llm_mode": active_llm_mode(),
    }


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.bootstrap_info = bootstrap_application()
    yield


app = FastAPI(
    title="NalVazhi — Rathinam College Early Support & Note-Grounded Tutor",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "https://localhost:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router.router)
app.include_router(radar_router.router)
app.include_router(guru_router.router)
app.include_router(heatmap_router.router)
app.include_router(assistant_router.router)


@app.get("/api/health")
def health():
    return {
        "status": "ok",
        "app": "NalVazhi",
        "college": "Rathinam College",
        "llm_mode": active_llm_mode(),
        "bootstrap": getattr(app.state, "bootstrap_info", {}),
    }
