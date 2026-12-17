from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "backend"))

from app.services.param2_client import Param2EmbeddingClient, Param2Error


def main() -> None:
    client = Param2EmbeddingClient()
    health = client.health_check()
    print("Param 2 Health Check:", health)
    if health["status"] != "ready":
        print("Skipping live smoke test: configure .env and PARAM_API_SPEC.md first.")
        sys.exit(0)

    samples = [
        "Internship completion certificate.",
        "ఇంటర్న్‌షిప్ పూర్తి చేసిన ధృవపత్రం.",
        "इंटर्नशिप पूरा करने का प्रमाण पत्र।",
        "Monthly electricity consumption bill.",
    ]
    try:
        vectors = client.embed_documents(samples)
        en_vec, te_vec, hi_vec, bill_vec = vectors
        sim_en_te = float(np.dot(en_vec, te_vec))
        sim_en_hi = float(np.dot(en_vec, hi_vec))
        sim_en_bill = float(np.dot(en_vec, bill_vec))
        print(f"Dimension detected: {en_vec.size}")
        print(f"Cosine(EN Internship, TE Internship): {sim_en_te:.4f}")
        print(f"Cosine(EN Internship, HI Internship): {sim_en_hi:.4f}")
        print(f"Cosine(EN Internship, Electricity Bill): {sim_en_bill:.4f}")
        print("Usage stats:", client.get_usage_statistics())
    except Param2Error as exc:
        print(f"Param 2 smoke test failed: {exc}")
        sys.exit(1)


if __name__ == "__main__":
    main()
