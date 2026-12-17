# PocketProof Evaluation Report

- **Run ID:** `eval-20261217T104935Z-ff26dc`
- **Dataset Size:** 100 synthetic documents (EN / TE / HI)
- **Evaluation Queries:** 120 labelled queries (English, Telugu, Hindi, Code-Mixed, Temporal, Negative)
- **Exact Duplicate Detection:** PASS (`DOC004` vs `DOC100`)
- **Equivalent Text Duplicate Detection:** PASS (`DOC001` vs `DOC098`)

## Benchmark Comparison

| Model | Status | Top-1 Acc | Recall@3 | Recall@5 | MRR | Cross-Lang Top-1 | No-Match Acc | Avg Latency (ms) |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| MODEL A: Filename Keyword Search | Completed | 0.357 | 0.491 | 0.518 | 0.423 | 0.152 | 0.875 | 0.16 |
| MODEL B: Full-Text BM25 Search | Completed | 0.750 | 0.777 | 0.777 | 0.765 | 0.457 | 0.250 | 6.13 |
| MODEL C: Param 2 Document Semantic Retrieval | Completed | 0.866 | 0.991 | 1.000 | 0.928 | 0.783 | 0.625 | 0.39 |
| MODEL D: Param 2 Doc + Chunk + Metadata Retrieval | Completed | 0.938 | 0.991 | 1.000 | 0.965 | 0.957 | 0.500 | 11.72 |

## Notes & Limitations
- Baseline models (Model A & Model B) are measured locally on the exact 100-document synthetic dataset.
- Semantic models (Model C & Model D) require live BharatGen Param 2 Embedding API credentials and `PARAM_API_SPEC.md` confirmation; results are never fabricated when the API is unconfigured.
