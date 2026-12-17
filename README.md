# PocketProof

**Tagline:** *Remember the meaning. Find the document.*  
**Category:** Multilingual Personal Document Intelligence Platform  
**Competition:** BharatGen Embeddathon 2026 — Techfest 2026-27, IIT Bombay  
**Live Streamlit App:** https://pocketproof-jjnaomytcdragi5zkmhkmg.streamlit.app/  
**Evaluation Report:** [EVALUATION.md](EVALUATION.md) | **Per-Query Log:** [query_predictions.csv](data/evaluation/query_predictions.csv)

---

## Problem Statement
People store personal documents across laptops, phones, email attachments, and messaging apps with meaningless filenames (`IMG_20250730_001.pdf`, `Document_Final_2.pdf`, `Scan_Final_Updated.pdf`). Users remember *why* a document exists (e.g., completing an internship last summer) or remember it in their preferred Indian language (Telugu, Hindi, or English), but forget the exact filename or original document terminology.

## Proposed Solution
PocketProof is a local-first, privacy-preserving personal document intelligence platform powered strictly by **BharatGen Param 2 Embedding** as its sole AI model. Users can:
1. Search documents across **English, Telugu, Hindi**, and code-mixed queries by meaning rather than filename.
2. Inspect transparent matching passages, page numbers, and similarity scores, and preview/download original documents.
3. Evaluate **Purpose-Based Document Readiness** against task checklists (e.g., Scholarship, College Admission, Employment Onboarding) with mutually exclusive matching and safe ZIP bundle export.
4. Detect 3 tiers of duplicates/versions (SHA-256 exact, normalized text hash, and semantic version chains).
5. Track document validity and expiry dates in `Asia/Kolkata` with `.ics` calendar reminder exports.

## Architecture

```mermaid
flowchart LR
    User["User (EN / TE / HI)"] --> UI["React + TypeScript + Tailwind"]
    UI --> API["FastAPI REST Backend"]
    API --> Parser["Local Extractor (PyMuPDF, python-docx, CSV/TXT)"]
    Parser --> Privacy["Deterministic PII Masking & Consent Gate"]
    Privacy --> Chunker["Sentence-Aware Chunker"]
    Chunker --> Param2["Param2EmbeddingClient (HTTPS)"]
    Param2 <--> API_BG["BharatGen Param 2 Embedding"]
    API --> Store[("SQLite + NumPy Vector Store")]
    API --> Engines["Search | Readiness | Duplicates | Expiry"]
```

## Technology Stack
- **Frontend:** React 18, TypeScript, Vite, Tailwind CSS, React Router, TanStack Query, Axios, Recharts, React Dropzone, Framer Motion, Lucide React.
- **Backend:** Python 3.13, FastAPI, Uvicorn, SQLAlchemy, SQLite, Pydantic v2, NumPy, HTTPX, PyMuPDF, pypdf, python-docx, rank-bm25, Pytest.
- **Sole AI Model:** BharatGen Param 2 Embedding (configured exclusively via backend `.env` and `PARAM_API_SPEC.md`).

## Folder Structure
```text
PocketProof/
├── backend/
│   ├── app/
│   │   ├── main.py, config.py, database.py
│   │   ├── models/        # 11 SQLite tables
│   │   ├── schemas/       # Pydantic v2 contracts
│   │   ├── routes/        # REST API endpoints
│   │   ├── services/      # Param 2 client, parser, chunker, search, readiness, duplicates, expiry
│   │   └── utils/         # Security, hashing, Asia/Kolkata dates
│   ├── tests/             # Automated Pytest suite
│   └── requirements.txt
├── frontend/              # React + TypeScript + Tailwind CSS (10 pages, EN/TE/HI)
├── data/
│   ├── synthetic_documents/  # 100 generated demo docs + manifest.json
│   └── evaluation/           # 120 labelled queries + measured results
├── scripts/               # generate_demo_documents.py, seed_database.py, test_connection.py, generate_embeddings.py, evaluate.py
├── docs/                  # architecture.md, api_documentation.md, model_usage.md
├── setup.ps1              # Windows automated setup
├── start.ps1              # Windows single-command launcher
├── EVALUATION.md
├── DEMO.md
└── PROGRESS.md
```

## Installation & Quick Start (Windows)

### Option A: Automated Scripts
```powershell
.\setup.ps1
.\start.ps1
```

### Option B: Manual Commands
```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
cd frontend
npm install
npm run build
cd ..
.\.venv\Scripts\python.exe scripts\generate_demo_documents.py
.\.venv\Scripts\python.exe scripts\seed_database.py
```
Start backend & frontend in separate terminals:
```powershell
cd backend
..\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```
```powershell
cd frontend
npm run dev
```

### Option C: Streamlit UI (Local or Streamlit Community Cloud)
Live Deployment: https://pocketproof-jjnaomytcdragi5zkmhkmg.streamlit.app/

```powershell
.\.venv\Scripts\streamlit.exe run streamlit_app.py
```

- **Streamlit UI (Local):** `http://127.0.0.1:8501`
- **Frontend UI (React/Vite):** `http://127.0.0.1:5173`
- **Backend API:** `http://127.0.0.1:8000`
- **Swagger Docs:** `http://127.0.0.1:8000/docs`

## Environment Configuration
Copy `.env.example` to `.env` and populate your BharatGen credentials:
`PARAM_API_KEY`, `PARAM_API_URL`, `PARAM_MODEL_ID`, `APP_ENV`, `APP_TIMEZONE`, `BACKEND_PORT`, `FRONTEND_PORT`.  
Place the official BharatGen request/response specification in `PARAM_API_SPEC.md` and run:
```powershell
.\.venv\Scripts\python.exe scripts\test_connection.py
.\.venv\Scripts\python.exe scripts\generate_embeddings.py
.\.venv\Scripts\python.exe scripts\evaluate.py
```

## Measured Evaluation Results
*(From [EVALUATION.md](EVALUATION.md), Run ID `eval-20261217T104935Z-ff26dc` on 100 synthetic documents & 120 queries)*

| Model | Status | Top-1 Acc | Recall@3 | Recall@5 | MRR | Cross-Lang Top-1 | No-Match Acc | Avg Latency (ms) |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| MODEL A: Filename Keyword Search | Completed | 0.357 | 0.491 | 0.518 | 0.423 | 0.152 | 0.875 | 0.16 |
| MODEL B: Full-Text BM25 Search | Completed | 0.750 | 0.777 | 0.777 | 0.765 | 0.457 | 0.250 | 6.13 |
| MODEL C: Param 2 Document Semantic | Completed | 0.866 | 0.991 | 1.000 | 0.928 | 0.783 | 0.625 | 0.39 |
| MODEL D: Param 2 Doc + Chunk + Metadata | Completed | 0.938 | 0.991 | 1.000 | 0.965 | 0.957 | 0.500 | 11.72 |

## Privacy & Limitations
- Original documents and SQLite data stay strictly local; no public sharing links or external OCR/LLM calls exist.
- Deterministic regex PII masking runs before optional consented embedding, and users can inspect/edit the exact text before indexing or choose `Local Only` mode.
- Param 2 Embedding API access ends on 17 December 2026 at 6:00 PM IST per competition terms; after expiry, local storage, preview, keyword/BM25 search, exact duplicates, and expiry tracking continue working transparently.

## Open-Source Acknowledgements
FastAPI, SQLAlchemy, Pydantic, NumPy, HTTPX, PyMuPDF, pypdf, python-docx, rank-bm25, React, Vite, Tailwind CSS, TanStack Query, Lucide React, Recharts, React Dropzone, Framer Motion.
