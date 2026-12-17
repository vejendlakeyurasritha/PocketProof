# PocketProof REST API Reference

Interactive Swagger documentation is available at `/docs` and ReDoc at `/redoc` when the backend runs (`http://127.0.0.1:8000/docs`).

## Health & Dashboard
- `GET /api/health` — Backend health, SQLite document count, and Param 2 readiness status.
- `GET /api/dashboard` — Live database counts, recent documents, category counts, and API status.
- `GET /api/categories` — All 12 document categories with localized labels (`en`, `te`, `hi`) and counts.
- `GET /api/document-health` — Deterministic expiry buckets (`valid`, `expiring_7d`, `expiring_30d`, `expired`, `unknown`) in `Asia/Kolkata`.

## Documents
- `POST /api/documents/upload` — Upload single document with optional `local_only` and `grant_consent` flags.
- `POST /api/documents/upload-batch` — Bulk upload; one invalid file does not fail the batch.
- `GET /api/documents` — List and filter documents (`category`, `document_type`, `file_type`, `indexing_status`, `favourite_only`, `q`, `date_from`, `date_to`, `sort_by`).
- `GET /api/documents/{id}` — Full document metadata, extracted/redacted text, chunks, and category suggestions.
- `PATCH /api/documents/{id}` — Update metadata, favourite flag, local-only flag, or extracted text (rebuilds chunks & invalidates stale embeddings).
- `DELETE /api/documents/{id}` — Permanently deletes file on disk, chunks, embeddings, reminders, and collection links.
- `GET /api/documents/{id}/preview` — Inline safe file preview (`Content-Disposition: inline`).
- `GET /api/documents/{id}/download` — Attachment download.
- `GET /api/documents/{id}/related` — Discover semantically & metadata-related documents.
- `POST /api/documents/{id}/index` — Grant/deny indexing consent with optional user-edited redacted text.
- `POST /api/documents/{id}/reindex` — Re-embed consented document.
- `GET /api/documents/{id}/status` — Retrieve current indexing status and chunk count.

## Search
- `POST /api/search` — Auto mode (Param 2 semantic when configured & indexed; transparent BM25 keyword fallback otherwise).
- `POST /api/search/semantic` — Strict Param 2 semantic search.
- `POST /api/search/keyword` — Deterministic BM25 & exact keyword search (`param2_used: false`).

## Duplicates, Collections, Readiness, Reminders, Evaluation & Settings
- `GET /api/duplicates`, `POST /api/duplicates/scan`
- `GET /api/collections`, `POST /api/collections`, `DELETE /api/collections/{id}`
- `POST /api/collections/{id}/documents/{doc_id}`, `DELETE /api/collections/{id}/documents/{doc_id}`
- `GET /api/tasks`, `POST /api/tasks`, `POST /api/tasks/match`, `POST /api/tasks/{id}/readiness`
- `POST /api/bundles/download` — Path-traversal-safe ZIP archive export.
- `GET /api/reminders`, `POST /api/reminders`, `DELETE /api/reminders/{id}`, `GET /api/reminders/{id}/ics`
- `GET /api/evaluation/results`
- `GET /api/settings`, `PATCH /api/settings`, `POST /api/settings/reindex-all`, `POST /api/settings/export`, `POST /api/settings/reset-demo`
