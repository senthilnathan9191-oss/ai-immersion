import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
ROOT_DIR = BASE_DIR.parent

# Load .env from project root first, then backend/ if present
load_dotenv(ROOT_DIR / ".env")
load_dotenv(BASE_DIR / ".env")

DB_PATH = Path(os.getenv("NALVAZHI_DB_PATH", str(BASE_DIR / "nalvazhi.db")))
UPLOAD_DIR = Path(os.getenv("NALVAZHI_UPLOAD_DIR", str(BASE_DIR / "uploads")))
SAMPLE_NOTES_DIR = BASE_DIR / "sample_notes"
FAISS_DIR = BASE_DIR / "data" / "faiss"

JWT_SECRET = os.getenv("JWT_SECRET", "nalvazhi-rathinam-demo-secret-key")
JWT_ALGORITHM = "HS256"
JWT_EXPIRE_HOURS = int(os.getenv("JWT_EXPIRE_HOURS", "24"))

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip()
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "").strip()
LLM_PROVIDER = os.getenv("LLM_PROVIDER", "auto").strip().lower()

EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "all-MiniLM-L6-v2")
RAG_SIMILARITY_THRESHOLD = float(os.getenv("RAG_SIMILARITY_THRESHOLD", "0.35"))
