# PocketProof Evaluation Report

- **Run ID:** `eval-20261217T121720Z-49e300`
- **Dataset Size:** 100 synthetic documents (English, Telugu, Hindi — including meaningless filenames like `IMG_20250730_001.pdf` and `Document_Final_2.pdf`)
- **Evaluation Queries:** 120 labelled queries ([queries.json](data/evaluation/queries.json))
- **Per-Query Predictions Log:** [query_predictions.csv](data/evaluation/query_predictions.csv) (all 120 queries)
- **Exact Duplicate Detection:** PASS (`DOC004` vs `DOC100`)
- **Equivalent Text Duplicate Detection:** PASS (`DOC001` vs `DOC098`)

## 1. Benchmark Comparison (Param 2 vs Simple Keyword & BM25 Search)

| Model | Status | Top-1 Acc | Recall@3 | Recall@5 | MRR | Cross-Lang Top-1 | No-Match Acc | Avg Latency (ms) |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| MODEL A: Filename Keyword Search | Completed | 0.357 (35.7%) | 0.491 | 0.518 | 0.423 | 0.152 (15.2%) | 0.875 | 0.14 |
| MODEL B: Full-Text BM25 Search | Completed | 0.750 (75.0%) | 0.777 | 0.777 | 0.765 | 0.457 (45.6%) | 0.250 | 4.76 |
| MODEL C: Param 2 Document Semantic Retrieval | Completed | 0.866 (86.6%) | 0.991 | 1.000 | 0.928 | 0.783 (78.3%) | 0.625 | 0.41 |
| MODEL D: Param 2 Doc + Chunk + Metadata Retrieval | Completed | 0.938 (93.8%) | 0.991 | 1.000 | 0.965 | 0.957 (95.7%) | 0.500 | 12.32 |

## 2. Language-Wise Top-1 Accuracy Comparison

| Language | Queries | Model A (Filename Keyword) | Model B (Full-Text BM25) | Model D (Param 2 Doc+Chunk+Metadata) |
|---|---:|---:|---:|---:|
| English | 66 | 50.0% | 95.5% | 92.4% |
| Telugu | 22 | 9.1% | 40.9% | 95.5% |
| Hindi | 17 | 5.9% | 29.4% | 94.1% |
| Code-Mixed | 7 | 57.1% | 100.0% | 100.0% |

## 3. Sample Test Queries: What PocketProof Returned vs Keyword Search

| ID | Language | Test Query | Expected | Simple Keyword (Model A) | BM25 (Model B) | PocketProof Param 2 (Model D) | Result |
|---|---|---|---|---|---|---|---|
| Q001 | Telugu | గత సంవత్సరం నేను ఇంటర్న్‌షిప్ పూర్తి చేసిన సర్టిఫికెట్ ఎక్కడ ఉంది? | `DOC001, DOC098` | `No match` | `DOC053` | `DOC001` | PASS |
| Q002 | English | Show me the document proving that I completed my internship last summer. | `DOC001, DOC098` | `DOC002` | `DOC003` | `DOC035` | MISS |
| Q003 | Hindi | मुझे अपना इंटर्नशिप पूरा करने का प्रमाण पत्र दिखाओ। | `DOC001, DOC098` | `No match` | `DOC015` | `DOC001` | PASS |
| Q005 | English | Find the offer letter I got before starting my summer software internship. | `DOC002` | `DOC008` | `DOC028` | `DOC002` | PASS |
| Q009 | English | Show me the document I received after completing my online Python programming course. | `DOC004, DOC100` | `DOC002` | `DOC004` | `DOC004` | PASS |
| Q012 | English | Where is my final semester marksheet? | `DOC005` | `DOC002` | `DOC005` | `DOC005` | PASS |
| Q013 | Telugu | నా చివరి సెమిస్టర్ మార్కుల జాబితా కావాలి. | `DOC005, DOC014` | `No match` | `DOC014` | `DOC014` | PASS |
| Q014 | Hindi | मुझे अपनी अंतिम सेमेस्टर की मार्कशीट चाहिए। | `DOC005` | `No match` | `DOC078` | `DOC014` | MISS |
| Q016 | Telugu | నా ల్యాప్‌టాప్ కొన్న బిల్లు చూపించు. | `DOC069, DOC077` | `No match` | `DOC077` | `DOC077` | PASS |
| Q017 | Hindi | मेरे लैपटॉप की खरीद की रसीद कहाँ है? | `DOC069, DOC078` | `No match` | `DOC078` | `DOC078` | PASS |
| Q021 | Hindi | मेरा आय प्रमाण पत्र दिखाओ। | `DOC091, DOC093` | `No match` | `DOC093` | `DOC093` | PASS |
| Q022 | English | Find my current 2026 annual income certificate that is not expired. | `DOC091` | `DOC091` | `DOC091` | `DOC091` | PASS |
| Q028 | Telugu | గత సంవత్సరం ఆసుపత్రి బిల్లు ఎక్కడ ఉంది? | `DOC046, DOC053` | `No match` | `DOC053` | `DOC053` | PASS |
| Q057 | Code-Mixed | Mera internship completion certificate kahan save hai? | `DOC001, DOC098` | `DOC004` | `DOC001` | `DOC001` | PASS |
| Q061 | English | Find my international scuba diving license from Maldives. | `No match` | `No match` | `DOC019` | `No match` | PASS |
| Q062 | Telugu | నా విమాన పైలట్ లైసెన్స్ సర్టిఫికెట్ ఎక్కడ ఉంది? | `No match` | `No match` | `No match` | `DOC061` | MISS |

## 4. Notes & Limitations
- Measured on 100 local synthetic documents (`DEMO DOCUMENT - NOT VALID FOR OFFICIAL USE`) and 120 labelled queries across English, Telugu, Hindi, Code-Mixed, Temporal, Similar-Document Confusion, and Negative No-Match scenarios.
- Full per-query predictions for all 120 queries are saved in [data/evaluation/query_predictions.csv](data/evaluation/query_predictions.csv).
