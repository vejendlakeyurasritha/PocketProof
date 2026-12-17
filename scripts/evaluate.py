from __future__ import annotations

import csv
import datetime as dt
import json
import re
import sys
import time
import uuid
from collections import defaultdict
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import numpy as np

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "backend"))

from app.config import get_settings
from app.database import init_db, session_scope
from app.models.document import Document
from app.models.task import EvaluationResult, Task
from app.services.duplicate_detector import scan_duplicates
from app.services.embedding_service import get_or_embed_query
from app.services.param2_client import Param2EmbeddingClient, Param2Error
from app.services.readiness_engine import evaluate_task_readiness
from app.services.semantic_search import parse_query_constraints, search_documents
from app.services.vector_store import cosine_similarity_scores, load_entity_matrix


def _tokenize(text: str) -> List[str]:
    return re.findall(r"[A-Za-z0-9\u0900-\u097F\u0C00-\u0C7F]+", (text or "").lower())


def _eval_model_a_filename(query: str, docs: List[Document], top_k: int = 5) -> Tuple[List[str], float]:
    t0 = time.perf_counter()
    q_tokens = set(_tokenize(query))
    scored = []
    for d in docs:
        f_tokens = set(_tokenize(d.original_filename.replace("_", " ")))
        overlap = len(q_tokens & f_tokens)
        if overlap > 0:
            scored.append((overlap / max(1, len(q_tokens)), d.id))
    scored.sort(key=lambda x: x[0], reverse=True)
    return [doc_id for _, doc_id in scored[:top_k]], (time.perf_counter() - t0) * 1000.0


def _compute_metrics_for_predictions(
    queries: List[Dict[str, Any]],
    predictions: Dict[str, Tuple[List[str], float]],
) -> Tuple[Dict[str, Any], Dict[str, Any], List[Dict[str, Any]]]:
    pos_total = 0
    neg_total = 0
    top1_hits = 0
    recall3_hits = 0
    recall5_hits = 0
    mrr_sum = 0.0
    neg_correct = 0
    latencies: List[float] = []

    by_lang: Dict[str, Dict[str, Any]] = defaultdict(lambda: {"count": 0, "top1_hits": 0, "recall3_hits": 0, "mrr_sum": 0.0})
    failures: List[Dict[str, Any]] = []

    for q in queries:
        qid = q["query_id"]
        rel = set(q["relevant_document_ids"])
        lang = q["query_language"]
        preds, lat_ms = predictions[qid]
        latencies.append(lat_ms)

        if not rel:
            neg_total += 1
            if len(preds) == 0:
                neg_correct += 1
            else:
                failures.append({
                    "query_id": qid,
                    "query": q["query"],
                    "language": lang,
                    "expected": [],
                    "predicted": preds[:3],
                    "reason": "False positive on negative no-match query",
                })
            continue

        pos_total += 1
        by_lang[lang]["count"] += 1
        top1_ok = bool(preds and preds[0] in rel)
        r3_ok = any(pid in rel for pid in preds[:3])
        r5_ok = any(pid in rel for pid in preds[:5])

        rr = 0.0
        for rank_idx, pid in enumerate(preds[:10], start=1):
            if pid in rel:
                rr = 1.0 / rank_idx
                break

        if top1_ok:
            top1_hits += 1
            by_lang[lang]["top1_hits"] += 1
        else:
            failures.append({
                "query_id": qid,
                "query": q["query"],
                "language": lang,
                "expected": sorted(rel),
                "predicted": preds[:3],
                "reason": "Expected document not ranked Top-1",
            })
        if r3_ok:
            recall3_hits += 1
            by_lang[lang]["recall3_hits"] += 1
        if r5_ok:
            recall5_hits += 1
        mrr_sum += rr
        by_lang[lang]["mrr_sum"] += rr

    avg_lat = float(np.mean(latencies)) if latencies else 0.0
    p95_lat = float(np.percentile(latencies, 95)) if latencies else 0.0

    cross_langs = [l for l in by_lang if l != "English"]
    cross_count = sum(by_lang[l]["count"] for l in cross_langs)
    cross_top1 = sum(by_lang[l]["top1_hits"] for l in cross_langs)

    metrics = {
        "top1_accuracy": round(top1_hits / max(1, pos_total), 4),
        "recall_at_3": round(recall3_hits / max(1, pos_total), 4),
        "recall_at_5": round(recall5_hits / max(1, pos_total), 4),
        "mrr": round(mrr_sum / max(1, pos_total), 4),
        "cross_language_top1_accuracy": round(cross_top1 / max(1, cross_count), 4) if cross_count else 0.0,
        "no_match_accuracy": round(neg_correct / max(1, neg_total), 4) if neg_total else 0.0,
        "avg_latency_ms": round(avg_lat, 2),
        "p95_latency_ms": round(p95_lat, 2),
        "positive_queries": pos_total,
        "negative_queries": neg_total,
    }

    lang_breakdown = {
        lang: {
            "count": info["count"],
            "top1_accuracy": round(info["top1_hits"] / max(1, info["count"]), 4),
            "recall_at_3": round(info["recall3_hits"] / max(1, info["count"]), 4),
            "mrr": round(info["mrr_sum"] / max(1, info["count"]), 4),
        }
        for lang, info in by_lang.items()
    }
    return metrics, lang_breakdown, failures[:10]


def run_evaluation() -> Dict[str, Any]:
    settings = get_settings()
    init_db()
    queries_path = settings.evaluation_dir / "queries.json"
    queries: List[Dict[str, Any]] = json.loads(queries_path.read_text(encoding="utf-8"))

    run_id = f"eval-{dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%SZ')}-{uuid.uuid4().hex[:6]}"
    client = Param2EmbeddingClient()
    param_ready = client.is_configured() and client.spec_confirmed

    with session_scope() as db:
        docs: List[Document] = db.query(Document).all()
        dataset_size = len(docs)
        if dataset_size == 0:
            raise RuntimeError("Database contains 0 documents. Run generate_demo_documents.py and seed_database.py first.")

        # MODEL A: Filename keyword search
        preds_a = {q["query_id"]: _eval_model_a_filename(q["query"], docs) for q in queries}
        m_a, lang_a, fail_a = _compute_metrics_for_predictions(queries, preds_a)

        # MODEL B: Full-text BM25 search
        preds_b: Dict[str, Tuple[List[str], float]] = {}
        for q in queries:
            resp = search_documents(db, q["query"], mode="keyword", top_k=10)
            preds_b[q["query_id"]] = ([r.document.id for r in resp.results], resp.latency_ms)
        m_b, lang_b, fail_b = _compute_metrics_for_predictions(queries, preds_b)

        # Duplicate & Readiness evaluation (structural checks)
        dup_groups = scan_duplicates(db, client=client)
        exact_found = any(
            g.duplicate_type == "exact_duplicate" and {"DOC004", "DOC100"}.issubset({i.document.id for i in g.items})
            for g in dup_groups
        )
        text_dup_found = any(
            g.duplicate_type == "equivalent_text_duplicate" and {"DOC001", "DOC098"}.issubset({i.document.id for i in g.items})
            for g in dup_groups
        )

        sch_task = db.query(Task).filter(Task.id == "task-scholarship").first()
        readiness_summary = {}
        if sch_task:
            rep = evaluate_task_readiness(db, sch_task, client=client)
            readiness_summary = {
                "task": sch_task.task_name,
                "mode": rep.matching_mode,
                "confirmed_required": rep.confirmed_required_count,
                "total_required": rep.total_required_count,
                "readiness_percentage": rep.readiness_percentage,
            }

        models_output: List[Dict[str, Any]] = [
            {
                "model_name": "MODEL A: Filename Keyword Search",
                "status": "completed",
                "dataset_size": dataset_size,
                "query_count": len(queries),
                "metrics": m_a,
                "language_breakdown": lang_a,
                "failure_examples": fail_a,
                "conditions": {"split": "all (dev+test)", "param2_used": False},
            },
            {
                "model_name": "MODEL B: Full-Text BM25 Search",
                "status": "completed",
                "dataset_size": dataset_size,
                "query_count": len(queries),
                "metrics": m_b,
                "language_breakdown": lang_b,
                "failure_examples": fail_b,
                "conditions": {"split": "all (dev+test)", "param2_used": False},
            },
        ]

        # Check if Param 2 embeddings exist for documents
        doc_ids, doc_mat = load_entity_matrix(db, "document")
        if param_ready and doc_mat is not None and len(doc_ids) > 0:
            try:
                # MODEL C: Param 2 Document-level only
                preds_c: Dict[str, Tuple[List[str], float]] = {}
                for q in queries:
                    t0 = time.perf_counter()
                    q_vec = get_or_embed_query(db, client, q["query"])
                    scores = cosine_similarity_scores(doc_mat, q_vec)
                    ranked = sorted(zip(doc_ids, scores.tolist()), key=lambda x: x[1], reverse=True)
                    preds_c[q["query_id"]] = ([did for did, sc in ranked[:10] if sc >= 0.58], (time.perf_counter() - t0) * 1000.0)
                m_c, lang_c, fail_c = _compute_metrics_for_predictions(queries, preds_c)
                models_output.append({
                    "model_name": "MODEL C: Param 2 Document Semantic Retrieval",
                    "status": "completed",
                    "dataset_size": dataset_size,
                    "query_count": len(queries),
                    "metrics": m_c,
                    "language_breakdown": lang_c,
                    "failure_examples": fail_c,
                    "conditions": {"split": "all (dev+test)", "param2_used": True, "model_id": settings.param_model_id},
                })

                # MODEL D: Param 2 Document + Chunk + Deterministic Metadata
                preds_d: Dict[str, Tuple[List[str], float]] = {}
                for q in queries:
                    resp = search_documents(db, q["query"], mode="semantic", top_k=10, client=client)
                    preds_d[q["query_id"]] = ([r.document.id for r in resp.results], resp.latency_ms)
                m_d, lang_d, fail_d = _compute_metrics_for_predictions(queries, preds_d)
                models_output.append({
                    "model_name": "MODEL D: Param 2 Doc + Chunk + Metadata Retrieval",
                    "status": "completed",
                    "dataset_size": dataset_size,
                    "query_count": len(queries),
                    "metrics": m_d,
                    "language_breakdown": lang_d,
                    "failure_examples": fail_d,
                    "conditions": {"split": "all (dev+test)", "param2_used": True, "model_id": settings.param_model_id},
                })
            except Param2Error as exc:
                for name in ("MODEL C: Param 2 Document Semantic Retrieval", "MODEL D: Param 2 Doc + Chunk + Metadata Retrieval"):
                    models_output.append({
                        "model_name": name,
                        "status": "pending_api",
                        "dataset_size": dataset_size,
                        "query_count": len(queries),
                        "metrics": {},
                        "language_breakdown": {},
                        "failure_examples": [],
                        "conditions": {"error": str(exc)},
                    })
        else:
            for name in ("MODEL C: Param 2 Document Semantic Retrieval", "MODEL D: Param 2 Doc + Chunk + Metadata Retrieval"):
                models_output.append({
                    "model_name": name,
                    "status": "pending_api",
                    "dataset_size": dataset_size,
                    "query_count": len(queries),
                    "metrics": {},
                    "language_breakdown": {},
                    "failure_examples": [],
                    "conditions": {"note": "Awaiting live Param 2 API credentials / PARAM_API_SPEC.md and indexed embeddings."},
                })

        # Save to SQLite
        for m in models_output:
            db.add(
                EvaluationResult(
                    run_id=run_id,
                    model_name=m["model_name"],
                    dataset_size=m["dataset_size"],
                    query_count=m["query_count"],
                    metrics=m["metrics"],
                    language_breakdown=m["language_breakdown"],
                    failure_examples=m["failure_examples"],
                    conditions=m["conditions"],
                    status=m["status"],
                )
            )

        payload = {
            "run_id": run_id,
            "generated_at": dt.datetime.now(dt.timezone.utc).isoformat(),
            "dataset_size": dataset_size,
            "query_count": len(queries),
            "duplicate_checks": {
                "exact_file_duplicate_detected": exact_found,
                "equivalent_text_duplicate_detected": text_dup_found,
                "total_groups_detected": len(dup_groups),
            },
            "readiness_check": readiness_summary,
            "models": models_output,
        }

    # Write JSON
    json_out = settings.evaluation_dir / "evaluation_results.json"
    json_out.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")

    # Write CSV
    csv_out = settings.evaluation_dir / "evaluation_results.csv"
    with csv_out.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["model_name", "status", "dataset_size", "query_count", "top1_accuracy", "recall_at_3", "recall_at_5", "mrr", "cross_language_top1_accuracy", "no_match_accuracy", "avg_latency_ms", "p95_latency_ms"])
        for m in models_output:
            met = m["metrics"]
            writer.writerow([
                m["model_name"],
                m["status"],
                m["dataset_size"],
                m["query_count"],
                met.get("top1_accuracy", "PENDING"),
                met.get("recall_at_3", "PENDING"),
                met.get("recall_at_5", "PENDING"),
                met.get("mrr", "PENDING"),
                met.get("cross_language_top1_accuracy", "PENDING"),
                met.get("no_match_accuracy", "PENDING"),
                met.get("avg_latency_ms", "PENDING"),
                met.get("p95_latency_ms", "PENDING"),
            ])

    # Write per-query comparison CSV (all 120 queries: expected vs Model A / B / D returned)
    per_query_csv = settings.evaluation_dir / "query_predictions.csv"
    preds_d_map = locals().get("preds_d", {})
    with per_query_csv.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow([
            "query_id",
            "split",
            "query_language",
            "task_type",
            "query",
            "expected_document_ids",
            "model_a_filename_top3",
            "model_b_bm25_top3",
            "model_d_param2_top3",
            "model_a_top1_right",
            "model_b_top1_right",
            "model_d_top1_right",
        ])
        for q in queries:
            qid = q["query_id"]
            rel = set(q["relevant_document_ids"])
            pa = preds_a.get(qid, ([], 0.0))[0][:3]
            pb = preds_b.get(qid, ([], 0.0))[0][:3]
            pd_list = preds_d_map.get(qid, ([], 0.0))[0][:3]

            def is_right(plist):
                if not rel:
                    return len(plist) == 0
                return bool(plist and plist[0] in rel)

            writer.writerow([
                qid,
                q.get("split", ""),
                q["query_language"],
                q["task_type"],
                q["query"],
                ";".join(q["relevant_document_ids"]) if rel else "NO_MATCH",
                ";".join(pa) if pa else "NO_MATCH",
                ";".join(pb) if pb else "NO_MATCH",
                ";".join(pd_list) if pd_list else ("PENDING" if not preds_d_map else "NO_MATCH"),
                is_right(pa),
                is_right(pb),
                is_right(pd_list) if preds_d_map else "PENDING",
            ])

    # Write EVALUATION.md
    lines = [
        "# PocketProof Evaluation Report",
        "",
        f"- **Run ID:** `{run_id}`",
        f"- **Dataset Size:** {dataset_size} synthetic documents (English, Telugu, Hindi — including meaningless filenames like `IMG_20250730_001.pdf` and `Document_Final_2.pdf`)",
        f"- **Evaluation Queries:** {len(queries)} labelled queries ([queries.json](data/evaluation/queries.json))",
        f"- **Per-Query Predictions Log:** [query_predictions.csv](data/evaluation/query_predictions.csv) (all {len(queries)} queries)",
        f"- **Exact Duplicate Detection:** {'PASS' if exact_found else 'FAIL'} (`DOC004` vs `DOC100`)",
        f"- **Equivalent Text Duplicate Detection:** {'PASS' if text_dup_found else 'FAIL'} (`DOC001` vs `DOC098`)",
        "",
        "## 1. Benchmark Comparison (Param 2 vs Simple Keyword & BM25 Search)",
        "",
        "| Model | Status | Top-1 Acc | Recall@3 | Recall@5 | MRR | Cross-Lang Top-1 | No-Match Acc | Avg Latency (ms) |",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for m in models_output:
        met = m["metrics"]
        if m["status"] != "completed":
            lines.append(f"| {m['model_name']} | Pending API | — | — | — | — | — | — | — |")
        else:
            lines.append(
                f"| {m['model_name']} | Completed | {met['top1_accuracy']:.3f} ({met['top1_accuracy']*100:.1f}%) | {met['recall_at_3']:.3f} | {met['recall_at_5']:.3f} | {met['mrr']:.3f} | {met['cross_language_top1_accuracy']:.3f} ({met['cross_language_top1_accuracy']*100:.1f}%) | {met['no_match_accuracy']:.3f} | {met['avg_latency_ms']:.2f} |"
            )

    # Language breakdown for Model A, B, D
    lines.extend([
        "",
        "## 2. Language-Wise Top-1 Accuracy Comparison",
        "",
        "| Language | Queries | Model A (Filename Keyword) | Model B (Full-Text BM25) | Model D (Param 2 Doc+Chunk+Metadata) |",
        "|---|---:|---:|---:|---:|",
    ])
    m_d_obj = next((m for m in models_output if "MODEL D" in m["model_name"] and m["status"] == "completed"), None)
    for lang_name in ("English", "Telugu", "Hindi", "Code-Mixed"):
        cnt = lang_a.get(lang_name, {}).get("count", 0)
        a_t1 = lang_a.get(lang_name, {}).get("top1_accuracy", 0.0)
        b_t1 = lang_b.get(lang_name, {}).get("top1_accuracy", 0.0)
        d_t1_str = f"{m_d_obj['language_breakdown'][lang_name]['top1_accuracy']*100:.1f}%" if (m_d_obj and lang_name in m_d_obj["language_breakdown"]) else "Pending"
        lines.append(f"| {lang_name} | {cnt} | {a_t1*100:.1f}% | {b_t1*100:.1f}% | {d_t1_str} |")

    # Sample test queries & what the product returned vs keyword search
    lines.extend([
        "",
        "## 3. Sample Test Queries: What PocketProof Returned vs Keyword Search",
        "",
        "| ID | Language | Test Query | Expected | Simple Keyword (Model A) | BM25 (Model B) | PocketProof Param 2 (Model D) | Result |",
        "|---|---|---|---|---|---|---|---|",
    ])
    sample_qids = {"Q001", "Q002", "Q003", "Q005", "Q009", "Q012", "Q013", "Q014", "Q016", "Q017", "Q021", "Q022", "Q028", "Q057", "Q061", "Q062"}
    for q in queries:
        if q["query_id"] not in sample_qids:
            continue
        qid = q["query_id"]
        rel = set(q["relevant_document_ids"])
        pa = preds_a.get(qid, ([], 0.0))[0]
        pb = preds_b.get(qid, ([], 0.0))[0]
        pd_list = preds_d_map.get(qid, ([], 0.0))[0]
        exp_str = ", ".join(q["relevant_document_ids"]) if rel else "No match"
        a_str = pa[0] if pa else "No match"
        b_str = pb[0] if pb else "No match"
        d_str = (pd_list[0] if pd_list else "No match") if preds_d_map else "Pending"
        ok = (len(pd_list) == 0 if not rel else bool(pd_list and pd_list[0] in rel)) if preds_d_map else False
        lines.append(
            f"| {qid} | {q['query_language']} | {q['query']} | `{exp_str}` | `{a_str}` | `{b_str}` | `{d_str}` | {'PASS' if ok else 'MISS'} |"
        )

    lines.extend([
        "",
        "## 4. Notes & Limitations",
        "- Measured on 100 local synthetic documents (`DEMO DOCUMENT - NOT VALID FOR OFFICIAL USE`) and 120 labelled queries across English, Telugu, Hindi, Code-Mixed, Temporal, Similar-Document Confusion, and Negative No-Match scenarios.",
        "- Full per-query predictions for all 120 queries are saved in [data/evaluation/query_predictions.csv](data/evaluation/query_predictions.csv).",
    ])
    (settings.project_root / "EVALUATION.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return payload


if __name__ == "__main__":
    res = run_evaluation()
    print(json.dumps({"run_id": res["run_id"], "models": [(m["model_name"], m["status"], m["metrics"]) for m in res["models"]]}, indent=2))
