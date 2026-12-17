# PocketProof Model Call Inventory

**Sole Permitted AI Model:** BharatGen Param 2 Embedding  
**Client Service:** `backend/app/services/param2_client.py` (`Param2EmbeddingClient`)

Every runtime AI call in PocketProof is routed through `Param2EmbeddingClient` and documented below.

| Call Path | Purpose | Data Sent | Trigger | Frequency | Cache Behaviour | Batch Behaviour |
|---|---|---|---|---|---|---|
| 1. Health Verification | Verify configuration & HTTPS readiness (`health_check`) | None (config check) / minimal synthetic probe in `test_connection.py` | Startup / Settings / CLI test | On demand | N/A | Single |
| 2. Document Indexing | Embed document-level summary (`embed_single_document`) | User-consented, PII-masked metadata + headings + lead passage | User upload with consent or manual Index click | Once per document version | SHA-256 `content_hash` cache in SQLite `embeddings` | Batched up to `PARAM_BATCH_SIZE` |
| 3. Chunk Indexing | Embed sentence-aware document passages (`embed_single_document`) | User-consented, PII-masked chunk text + title prefix | Alongside document indexing | Once per unique chunk | SHA-256 `content_hash` cache in SQLite `embeddings` | Batched up to `PARAM_BATCH_SIZE` |
| 4. Category Descriptions | Embed 12 category descriptions + examples (`ensure_reference_embeddings`) | Static human-authored category descriptions | First consented indexing / classification | Once per category | Cached in SQLite `embeddings` (`entity_type='category'`) | Single batch of 12 |
| 5. Semantic Search | Embed user's natural-language query (`get_or_embed_query`) | User query string (EN/TE/HI/code-mixed) | `POST /api/search` or `/api/search/semantic` | Per unique search query | Cached by query SHA-256 in `query_cache` | Single query (`input_type='query'`) |
| 6. Task Descriptions | Embed checklist task descriptions (`ensure_reference_embeddings`) | Static fictional checklist task descriptions | Stage 1 Task Readiness matching | Once per task | Cached in SQLite `embeddings` (`entity_type='task'`) | Batched |
| 7. Checklist Requirements | Embed individual checklist requirements (`ensure_reference_embeddings`) | Requirement name, description, accepted doc types | Stage 2 Readiness matching | Once per requirement | Cached in SQLite `embeddings` (`entity_type='requirement'`) | Batched |
| 8. Evaluation Queries | Benchmark retrieval accuracy (`scripts/evaluate.py`) | 120 labelled evaluation queries (`data/evaluation/queries.json`) | Manual CLI benchmark run | On evaluation run | Uses evaluation loop | Sequential / query |
