from __future__ import annotations

import hashlib
import re
import uuid
from pathlib import Path

ALLOWED_EXTENSIONS = {
    ".pdf",
    ".docx",
    ".txt",
    ".csv",
    ".png",
    ".jpg",
    ".jpeg",
    ".webp",
}

ALLOWED_MIME_PREFIXES = (
    "application/pdf",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "text/plain",
    "text/csv",
    "application/csv",
    "image/png",
    "image/jpeg",
    "image/webp",
)


def compute_sha256_bytes(data: bytes) -> str:
    """Compute SHA-256 hex digest of raw file bytes."""
    return hashlib.sha256(data).hexdigest()


def compute_sha256_text(text: str) -> str:
    """Compute SHA-256 hex digest of UTF-8 text."""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def compute_normalized_text_hash(text: str) -> str:
    """Compute SHA-256 hash of whitespace/case/punctuation-normalized text for Type 2 duplicate checks."""
    normalized = re.sub(r"[\s\W_]+", " ", (text or "").lower(), flags=re.UNICODE).strip()
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()


def sanitize_filename(filename: str) -> str:
    """Strip directory components and dangerous characters from a filename."""
    base = Path(filename or "document").name
    cleaned = re.sub(r"[^A-Za-z0-9._\-\u0900-\u097F\u0C00-\u0C7F ]+", "_", base).strip()
    if not cleaned or cleaned in {".", ".."}:
        cleaned = "document"
    return cleaned[:180]


def generate_stored_filename(original_filename: str) -> str:
    """Generate a collision-free, path-safe stored filename preserving extension."""
    ext = Path(original_filename or "").suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        ext = ".bin"
    return f"{uuid.uuid4().hex}{ext}"


def safe_resolve_under(base_dir: Path, target_path: Path | str) -> Path:
    """Resolve target_path and verify it lies strictly within base_dir (prevents path traversal)."""
    base_resolved = base_dir.resolve()
    candidate = Path(target_path)
    if not candidate.is_absolute():
        candidate = base_resolved / candidate
    resolved = candidate.resolve()
    try:
        resolved.relative_to(base_resolved)
    except ValueError as exc:
        raise ValueError("Invalid path outside allowed storage directory") from exc
    return resolved


def validate_archive_entry_name(name: str) -> str:
    """Ensure a ZIP entry filename is a clean single filename without path traversal."""
    cleaned = sanitize_filename(name)
    cleaned = cleaned.replace("/", "_").replace("\\", "_")
    if ".." in cleaned or cleaned.startswith("."):
        cleaned = f"doc_{uuid.uuid4().hex[:8]}"
    return cleaned
