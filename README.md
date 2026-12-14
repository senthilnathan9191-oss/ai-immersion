# NalVazhi — Rathinam College

> **"Spot early, support always."**

NalVazhi is a unified full-stack demo web application built for **Rathinam College** with one login, one SQLite database, and two core capabilities:

1. **NalVazhi Radar**: Early student support alerts using a scikit-learn Random Forest model on academic indicators only, with plain-English **SHAP** explanations (*"Attendance fell from 90% to 62% in 4 weeks..."*), supportive wording (*"May Need Support"* — never *"high risk"* or *"weak student"*), mentor action/outcome logging, and role-scoped Mentor AI Assistant.
2. **NalVazhi Guru**: A 24/7 private doubt-solving chatbot backed by **sentence-transformers + FAISS** over faculty-uploaded PDF/PPTX lecture notes. Answers strictly from the notes, cites exact Slide/Page numbers, replies `"Not found in the notes"` when unsupported, and logs only **anonymous topics** to power the Faculty **Confusion Heatmap** and Faculty AI Assistant.

---

## Tech Stack

- **Frontend**: React 18 + Tailwind CSS (Vite)
- **Backend**: Python FastAPI + SQLite
- **ML & Explainability**: `scikit-learn` (`RandomForestClassifier`) + `shap` (`TreeExplainer`)
- **RAG**: `sentence-transformers` (`all-MiniLM-L6-v2`) + `faiss-cpu` over `.pdf` (`pypdf`) and `.pptx` (`python-pptx`)
- **LLM**: `.env` placeholder (`GEMINI_API_KEY` or `OPENAI_API_KEY`) with automatic grounded mock fallback when no key is set
- **Voice**: Browser Web Speech API (`SpeechRecognition` for `en-IN` and `ta-IN`) + `SpeechSynthesis` (no audio is ever recorded or uploaded)

---

## Setup & Running Locally

### 1. Environment Configuration (Optional LLM Key)
```bash
cp .env.example .env
# Optionally set GEMINI_API_KEY or OPENAI_API_KEY in .env.
# Leave both blank to run with the built-in grounded mock fallback.
```

### 2. Backend Setup (FastAPI + SQLite)
```bash
cd backend
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8000
```
On startup, the backend automatically:
- Creates `backend/nalvazhi.db`
- Seeds 150 synthetic students (15 per mentor across 10 mentors), faculty, and demo student accounts
- Trains the Random Forest model and computes SHAP plain-English reasons
- Generates and indexes 3 sample lecture files (*Data Structures PPTX*, *DBMS PDF*, *Operating Systems PDF*) plus weekly anonymous confusion logs

### 3. Frontend Setup (React + Tailwind CSS)
If you have Node.js installed globally, or using the portable Node.js in `.tools/node`:
```bash
export PATH="$(pwd)/.tools/node/bin:$PATH"
cd frontend
npm install
npm run dev -- --host 127.0.0.1 --port 5173
```
Open **`http://localhost:5173`** (or **`http://127.0.0.1:5173`**).

### Microphone Access: Localhost vs HTTPS
Browsers only allow `SpeechRecognition` (microphone access) on **secure contexts**:
- **`http://localhost:5173`** and **`http://127.0.0.1:5173`** work out of the box on Chrome/Edge.
- If serving over a LAN IP or custom domain (e.g., for mobile phone testing), run Vite over **HTTPS** (for example using a reverse proxy like `caddy`/`mkcert` or Vite HTTPS config) because browsers block microphone permissions on plain `http://<LAN-IP>`.

---

## Demo Accounts (Password for all: `demo123`)

| Role | Username | Password | Notes |
| --- | --- | --- | --- |
| **Student 1** | `student1` | `demo123` | Priya Dharshini (`23CS001`). Shows mandatory Privacy Notice on first login, then opens NalVazhi Guru. |
| **Student 2** | `student2` | `demo123` | Aravind Kumar (`23CS016`). |
| **Mentor 1** | `mentor1` | `demo123` | Prof. Kavitha Narayanan — assigned 15 students including Priya (`23CS001`). |
| **Mentor 2** | `mentor2` | `demo123` | Prof. Rajeshwari Sundar — assigned 15 different students (use to verify RBAC isolation). |
| **Mentors 3–10** | `mentor3`..`mentor10` | `demo123` | 15 students each (150 students total). |
| **Faculty** | `faculty1` | `demo123` | Dr. Senthil Murugan — Confusion Heatmap, Note Upload, Faculty Assistant. |

---

## Branding Asset (`/assets/rathinam-logo.png`)

The app attempts to load `/assets/rathinam-logo.png` (from `frontend/public/assets/rathinam-logo.png`). Until the real college logo PNG is placed there, NalVazhi renders a placeholder SVG of three interlinked circles in both the header/login and the 6% opacity page watermark.

---

## Automated Privacy & Access Control Tests

```bash
cd backend
.venv/bin/python -m pytest -v
```
Tests verify:
- Cross-mentor RBAC isolation (`mentor1` receives `403 Forbidden` when requesting `mentor2`'s students or logging actions on them)
- Cross-role access control (students/faculty blocked from Radar; students/mentors blocked from Heatmap)
- Risk model excludes demographic (`gender`, `caste`, `religion`, `family_income`) and chat features
- `anonymous_confusion_logs` schema contains zero student IDs or question text
- Mandatory student Privacy Notice acknowledgement gate before using Guru
- Mentor Assistant scopes context strictly to the logged-in mentor's 15 students

---

## Known Limitations

- **Synthetic data**: The 150-student cohort, weekly attendance trends, internal marks, arrears-per-semester chart, and weeks-to-notice comparisons are generated synthetic demo data.
- **Mock LLM fallback**: When `GEMINI_API_KEY` and `OPENAI_API_KEY` are blank in `.env`, Guru and the AI Assistants use deterministic grounded mock responses built directly from retrieved notes / scoped student metrics.
- **Voice browser support**: Web Speech API (`SpeechRecognition`) works best in **Google Chrome** and **Microsoft Edge**; unsupported browsers automatically display a message and fall back to typing.
- **Tamil voice recognition**: `ta-IN` speech-to-text accuracy depends on browser/OS speech engines and may be less accurate than `en-IN` (users can always edit recognized text before sending).
- **No live Microsoft Teams or Microsoft login yet**: Sample notes are pre-seeded and additional PDF/PPTX files are uploaded manually in this demo.

## Future Work

- **Microsoft Entra ID (SSO) login**: Single sign-on using official Rathinam College `@rathinam...` Microsoft accounts (requires college IT approval and Azure/Entra app registration).
- **Automatic note sync from Microsoft Teams**: Automatically ingesting lecture PDFs/PPTXs posted by faculty in Teams channels via Microsoft Graph API (requires college IT & tenant admin consent).
