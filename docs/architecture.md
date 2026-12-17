# PocketProof System Architecture

## Overview
PocketProof is a local-first, privacy-preserving multilingual personal document intelligence platform built for **BharatGen Embeddathon 2026 (Techfest 2026-27, IIT Bombay)**.

## Design Principles
1. **Strict Single-Model AI Compliance:** BharatGen Param 2 Embedding is the sole AI model used anywhere in the system. No LLMs, no generative answers, no external rerankers, no OCR models, and no fallback third-party embedding models are used.
2. **Local-First Privacy:** Original documents (`storage/documents/`) and extracted text (`storage/database/pocketproof.db`) remain strictly on the user's machine. Sensitive identifiers (emails, phones, Aadhaar/PAN-like numbers, bank accounts, labeled addresses) are masked deterministically before optional consented embedding.
3. **Dual Representation Retrieval:** Each document is indexed with both a concise document-level representation and sentence-aware chunk-level representations (preserving page number, section heading, and character offsets) stored as L2-normalized `float32` vectors in SQLite.

## Architecture Diagram

```mermaid
flowchart TD
    UI["React + TypeScript + Tailwind UI<br/>(EN / TE / HI Interface)"] -->|/api/* Vite Proxy| API["FastAPI REST Backend"]
    API --> Ingest["Document Processing Pipeline<br/>(PyMuPDF, python-docx, CSV/TXT, SHA-256)"]
    Ingest --> Privacy["Deterministic PII Redaction<br/>& User Consent Gate"]
    Privacy --> Chunker["Sentence-Aware Chunker<br/>(Page, Heading, Offsets)"]
    Chunker --> Param2["Param2EmbeddingClient<br/>(HTTPS, Retry, Cache, L2 Norm)"]
    Param2 <-->|Official HTTPS API| BG["BharatGen Param 2 Embedding API"]
    Param2 --> SQLite[("SQLite + NumPy Vector Store<br/>11 Persistent Tables")]
    API --> Search["Multilingual Semantic & BM25 Search"]
    API --> Ready["Two-Stage Task Readiness Engine<br/>(Checklists + Safe ZIP Export)"]
    API --> Dup["3-Tier Duplicate & Version Detector<br/>(SHA-256 + Text Hash + Semantic)"]
    API --> Health["Expiry & Health Engine<br/>(Asia/Kolkata + .ICS Reminders)"]
    Search --> SQLite
    Ready --> SQLite
    Dup --> SQLite
    Health --> SQLite
```
