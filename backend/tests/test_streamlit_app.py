from __future__ import annotations

from pathlib import Path

from streamlit.testing.v1 import AppTest

ROOT_DIR = Path(__file__).resolve().parents[2]
APP_PATH = str(ROOT_DIR / "streamlit_app.py")


def test_streamlit_multipage_boot_and_navigation():
    at = AppTest.from_file(APP_PATH, default_timeout=20).run()
    assert not at.exception

    # Switch through every registered page and verify zero uncaught exceptions
    for page_path in (
        "app_pages/documents.py",
        "app_pages/upload.py",
        "app_pages/readiness.py",
        "app_pages/health_duplicates.py",
        "app_pages/evaluation_settings.py",
    ):
        at.switch_page(page_path).run()
        assert not at.exception, f"Exception on {page_path}: {at.exception}"
