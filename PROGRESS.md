# PocketProof — Development Progress Log

**Tagline:** Remember the meaning. Find the document.  
**Competition:** BharatGen Embeddathon 2026 (Techfest 2026-27, IIT Bombay)  
**Timezone:** Asia/Kolkata

## Status Summary

| Phase | Area | Status | Notes |
|---|---|---|---|
| 1 | Project Structure & Config | Completed | `.gitignore`, `.env.example`, modular `backend/`, `frontend/`, `scripts/`, `docs/` |
| 2 | Database & SQLAlchemy Models | Completed | 11 persistent SQLite tables with foreign keys & cascade deletion |
| 3 | Param 2 Client (`Param2EmbeddingClient`) | Completed & Live Verified | 2048-dim `param2-embedding`, batching, L2-norm, SQLite cache, EN/TE/HI smoke test verified |
| 4 | Document Processing & Privacy Pipeline | Completed | PDF/DOCX/TXT/CSV parsing, scanned PDF detection, PII masking & user consent |
| 5 | Semantic Search, Readiness, Duplicates, Expiry | Completed | NumPy vector store, BM25 fallback, two-stage readiness, 3-tier duplicates, ICS export |
| 6 | Synthetic Dataset (100 docs) & Seeder | Completed | 100 synthetic EN/TE/HI files + Section 12 primary demo docs indexed with Param 2 |
| 7 | React + TypeScript + Tailwind Frontend | Completed | 10+ screens, EN/TE/HI UI locales, `tsc --noEmit` & `vite build` pass |
| 8 | Evaluation Framework (120 queries) | Completed | Model A/B/C/D all measured (`Model D` Top-1: `0.9375`, Cross-Lang: `0.9565`, Recall@5: `1.000`) |
| 9 | Testing & Submission ZIP | Completed | 7/7 pytest tests pass; `PocketProof_Submission.zip` updated cleanly |

## Log
- **2026-12-17 12:10 IST:** Initialized workspace, `.gitignore`, `.env.example`.
- **2026-12-17 12:35 IST:** Implemented full FastAPI backend, 11 SQLite models, 100 synthetic documents, 120-query evaluation suite, and React+TS+Tailwind frontend.
- **2026-12-17 12:42 IST:** Fixed Windows `ZoneInfo("Asia/Kolkata")` fallback, BM25 small-corpus duplicate scoring, and model ID consistency; 7/7 pytest tests pass, `tsc` + `vite build` pass.
- **2026-12-17 15:35 IST:** Fixed Windows UTF-8 BOM handling in `.env` loader (`config.py`) and updated `start.ps1` + `vite.config.ts` to auto-select free ports when `8000`/`5173` are occupied.
- **2026-12-17 16:20 IST:** Verified live BharatGen `param2-embedding` API (`2048` dims, EN-TE `0.9403`, EN-HI `0.9518`, EN-Bill `0.4763`), embedded all 100 documents & 54 references, calibrated dev-split threshold (`0.58`) + owner/type alignment (`DOC001` #1 for Telugu query), and completed Model A/B/C/D benchmarks.
