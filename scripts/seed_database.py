from __future__ import annotations

import argparse
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "backend"))

from app.database import init_db, session_scope
from app.services.demo_seeder import seed_demo_documents
from app.services.param2_client import Param2EmbeddingClient


def main() -> None:
    parser = argparse.ArgumentParser(description="Seed PocketProof SQLite database with synthetic demo documents.")
    parser.add_argument("--consent-index", action="store_true", help="Run Param 2 embedding indexing for seeded docs if API is configured.")
    parser.add_argument("--reset", action="store_true", help="Reset existing demo documents before seeding.")
    args = parser.parse_args()

    init_db()
    client = Param2EmbeddingClient()
    grant_consent = bool(args.consent_index and client.is_configured() and client.spec_confirmed)

    with session_scope() as db:
        result = seed_demo_documents(db, grant_consent=grant_consent, reset=args.reset)
    print(f"Database seed complete: {result}")


if __name__ == "__main__":
    main()
