from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional
from urllib.parse import urlparse

import httpx
import numpy as np

from app.config import Settings, get_settings


class Param2Error(Exception):
    """Base exception for Param 2 Embedding API failures."""


class Param2NotConfiguredError(Param2Error):
    """Raised when PARAM_API_KEY, PARAM_API_URL, PARAM_MODEL_ID, or spec adapter is missing."""


class Param2AuthError(Param2Error):
    """Raised on HTTP 401/403 authentication errors."""


class Param2RateLimitError(Param2Error):
    """Raised when rate limits persist after retries."""


class Param2ValidationError(Param2Error):
    """Raised when API response or embedding vector fails strict validation."""


@dataclass
class UsageStatistics:
    total_requests: int = 0
    total_texts_embedded: int = 0
    query_calls: int = 0
    document_calls: int = 0
    cache_hits: int = 0
    retry_count: int = 0
    error_count: int = 0
    last_latency_ms: Optional[float] = None
    detected_dimension: Optional[int] = None
    model_identifier: str = ""
    spec_confirmed: bool = False
    call_log: List[Dict[str, Any]] = field(default_factory=list)


class Param2EmbeddingClient:
    """
    Central client for BharatGen Param 2 Embedding API.

    Security & Compliance:
    - Reads credentials exclusively from backend Settings (.env).
    - Never logs API keys, raw private document text, or secret headers.
    - Never falls back to alternative AI models or synthetic/fake vectors.
    - Requires HTTPS endpoint and validated response vectors.
    """

    def __init__(
        self,
        settings: Optional[Settings] = None,
        transport: Optional[httpx.BaseTransport] = None,
        spec_adapter_confirmed: bool = False,
    ) -> None:
        self.settings = settings or get_settings()
        self._transport = transport
        # Until PARAM_API_SPEC.md is provided (or unit test injects mock transport),
        # do not guess an undocumented request/response format.
        spec_file = self.settings.project_root / "PARAM_API_SPEC.md"
        self.spec_confirmed = spec_adapter_confirmed or (self._transport is not None) or spec_file.exists()
        self.stats = UsageStatistics(
            model_identifier=self.settings.param_model_id,
            spec_confirmed=self.spec_confirmed,
        )

    def is_configured(self) -> bool:
        return bool(
            self.settings.param_api_key.strip()
            and self.settings.param_api_url.strip()
            and self.settings.param_model_id.strip()
        )

    def _validate_endpoint_url(self, url: str) -> str:
        parsed = urlparse(url.strip())
        if parsed.scheme != "https" or not parsed.netloc:
            raise Param2NotConfiguredError(
                "PARAM_API_URL must be a confirmed official HTTPS endpoint."
            )
        return url.strip()

    def _ensure_ready(self) -> str:
        if not self.is_configured():
            raise Param2NotConfiguredError(
                "Param 2 API credentials are not configured in .env (PARAM_API_KEY, PARAM_API_URL, PARAM_MODEL_ID)."
            )
        if not self.spec_confirmed:
            raise Param2NotConfiguredError(
                "Official PARAM_API_SPEC.md is not yet present; awaiting redacted BharatGen request/response format."
            )
        return self._validate_endpoint_url(self.settings.param_api_url)

    def _build_headers(self) -> Dict[str, str]:
        return {
            "Authorization": f"Bearer {self.settings.param_api_key.strip()}",
            "Content-Type": "application/json",
            "Accept": "application/json",
        }

    def _build_payload(self, texts: List[str]) -> Dict[str, Any]:
        # Strictly send only documented fields ("model" and "input"); never send extra fields like "input_type".
        input_val: Any = texts[0] if len(texts) == 1 else texts
        return {
            "model": self.settings.param_model_id.strip(),
            "input": input_val,
        }

    @staticmethod
    def validate_embedding(vector: Any, expected_dim: Optional[int] = None) -> np.ndarray:
        """Validate a single embedding vector and return an L2-normalized float32 ndarray."""
        if not isinstance(vector, (list, tuple, np.ndarray)):
            raise Param2ValidationError("Embedding vector must be a sequence of numbers.")
        arr = np.asarray(vector, dtype=np.float32)
        if arr.ndim != 1 or arr.size == 0:
            raise Param2ValidationError("Embedding vector must be a non-empty 1D array.")
        if not np.all(np.isfinite(arr)):
            raise Param2ValidationError("Embedding vector contains NaN or Inf values.")
        if expected_dim is not None and arr.size != expected_dim:
            raise Param2ValidationError(
                f"Inconsistent embedding dimension: expected {expected_dim}, got {arr.size}."
            )
        norm = float(np.linalg.norm(arr))
        if norm <= 1e-12:
            raise Param2ValidationError("Embedding vector has zero norm.")
        return (arr / norm).astype(np.float32)

    def validate_response(self, response_json: Any, expected_count: int) -> List[np.ndarray]:
        """Validate response JSON, preserve input order, detect dimensionality, and normalize vectors."""
        if not isinstance(response_json, dict):
            raise Param2ValidationError("Param 2 API response must be a JSON object.")

        raw_vectors: Optional[List[Any]] = None
        if isinstance(response_json.get("data"), list):
            items = response_json["data"]
            if len(items) != expected_count:
                raise Param2ValidationError(
                    f"Response count mismatch: expected {expected_count}, received {len(items)}."
                )
            # Preserve explicit index ordering if present
            if all(isinstance(item, dict) and "index" in item for item in items):
                items = sorted(items, key=lambda x: int(x["index"]))
            raw_vectors = [
                item["embedding"] if isinstance(item, dict) and "embedding" in item else item
                for item in items
            ]
        elif isinstance(response_json.get("embeddings"), list):
            raw_vectors = response_json["embeddings"]
            if len(raw_vectors) != expected_count:
                raise Param2ValidationError(
                    f"Response count mismatch: expected {expected_count}, received {len(raw_vectors)}."
                )

        if raw_vectors is None:
            raise Param2ValidationError("Param 2 API response missing recognized embedding array.")

        normalized: List[np.ndarray] = []
        expected_dim = self.stats.detected_dimension
        for vec in raw_vectors:
            arr = self.validate_embedding(vec, expected_dim=expected_dim)
            if expected_dim is None:
                expected_dim = int(arr.size)
                self.stats.detected_dimension = expected_dim
            normalized.append(arr)

        return normalized

    def _post_with_retries(self, url: str, payload: Dict[str, Any]) -> Dict[str, Any]:
        max_retries = max(1, self.settings.param_max_retries)
        timeout = self.settings.param_timeout_seconds

        last_exc: Optional[Exception] = None
        for attempt in range(max_retries):
            start = time.perf_counter()
            try:
                client_kwargs: Dict[str, Any] = {"timeout": timeout}
                if self._transport is not None:
                    client_kwargs["transport"] = self._transport
                with httpx.Client(**client_kwargs) as client:
                    resp = client.post(url, headers=self._build_headers(), json=payload)

                latency_ms = round((time.perf_counter() - start) * 1000.0, 2)
                self.stats.last_latency_ms = latency_ms

                if resp.status_code in (401, 403):
                    self.stats.error_count += 1
                    raise Param2AuthError(f"Param 2 authentication failed with status {resp.status_code}.")

                if resp.status_code == 429 or resp.status_code >= 500:
                    self.stats.retry_count += 1
                    if attempt < max_retries - 1:
                        retry_after = resp.headers.get("Retry-After")
                        delay = float(retry_after) if retry_after and retry_after.isdigit() else (0.5 * (2 ** attempt))
                        time.sleep(min(delay, 5.0))
                        continue
                    self.stats.error_count += 1
                    if resp.status_code == 429:
                        raise Param2RateLimitError("Param 2 API rate limit exceeded after retries.")
                    raise Param2Error(f"Param 2 API server error ({resp.status_code}).")

                if resp.status_code >= 400:
                    self.stats.error_count += 1
                    raise Param2Error(f"Param 2 API rejected request with HTTP {resp.status_code}.")

                return resp.json()

            except (httpx.TimeoutException, httpx.TransportError) as exc:
                last_exc = exc
                self.stats.retry_count += 1
                if attempt < max_retries - 1:
                    time.sleep(0.4 * (2 ** attempt))
                    continue
                self.stats.error_count += 1
                raise Param2Error(f"Param 2 API network/timeout error: {type(exc).__name__}") from exc

        raise Param2Error(f"Param 2 API failed: {last_exc}")

    def embed_batch(self, texts: List[str], input_type: str = "document") -> List[np.ndarray]:
        """Generate normalized embeddings for a batch of texts, preserving order."""
        if not texts:
            return []
        cleaned = [t.strip() for t in texts]
        if any(not t for t in cleaned):
            raise Param2ValidationError("Cannot embed empty text inputs.")

        url = self._ensure_ready()
        batch_size = max(1, self.settings.param_batch_size)
        results: List[np.ndarray] = []

        for idx in range(0, len(cleaned), batch_size):
            batch = cleaned[idx : idx + batch_size]
            payload = self._build_payload(batch)
            self.stats.total_requests += 1
            try:
                response_json = self._post_with_retries(url, payload)
                vectors = self.validate_response(response_json, expected_count=len(batch))
            except Param2Error:
                # If multi-item list input is rejected by endpoint, fall back to single-string requests
                if len(batch) > 1:
                    vectors = []
                    for single in batch:
                        self.stats.total_requests += 1
                        single_resp = self._post_with_retries(url, self._build_payload([single]))
                        vectors.extend(self.validate_response(single_resp, expected_count=1))
                else:
                    raise
            results.extend(vectors)
            self.stats.total_texts_embedded += len(batch)
            if input_type == "query":
                self.stats.query_calls += len(batch)
            else:
                self.stats.document_calls += len(batch)
            self.stats.call_log.append(
                {
                    "input_type": input_type,
                    "batch_size": len(batch),
                    "latency_ms": self.stats.last_latency_ms,
                    "dimension": self.stats.detected_dimension,
                }
            )
            if len(self.stats.call_log) > 100:
                self.stats.call_log = self.stats.call_log[-100:]

        return results

    def embed_query(self, text: str) -> np.ndarray:
        """Embed a single natural-language search query."""
        vectors = self.embed_batch([text], input_type="query")
        return vectors[0]

    def embed_documents(self, texts: List[str]) -> List[np.ndarray]:
        """Embed multiple document passages or summaries."""
        return self.embed_batch(texts, input_type="document")

    def health_check(self) -> Dict[str, Any]:
        """Check configuration, spec readiness, and optionally live API health."""
        spec_exists = (self.settings.project_root / "PARAM_API_SPEC.md").exists()
        configured = self.is_configured()
        status = "ready" if (configured and self.spec_confirmed) else "awaiting_configuration"
        message = (
            "Param 2 credentials and API specification are configured."
            if status == "ready"
            else (
                "Awaiting PARAM_API_SPEC.md and/or .env credentials (PARAM_API_KEY, PARAM_API_URL, PARAM_MODEL_ID)."
            )
        )
        return {
            "configured": configured,
            "spec_present": spec_exists,
            "spec_confirmed": self.spec_confirmed,
            "status": status,
            "model_identifier": self.settings.param_model_id or None,
            "detected_dimension": self.stats.detected_dimension,
            "message": message,
        }

    def get_usage_statistics(self) -> Dict[str, Any]:
        return {
            "total_requests": self.stats.total_requests,
            "total_texts_embedded": self.stats.total_texts_embedded,
            "query_calls": self.stats.query_calls,
            "document_calls": self.stats.document_calls,
            "cache_hits": self.stats.cache_hits,
            "retry_count": self.stats.retry_count,
            "error_count": self.stats.error_count,
            "last_latency_ms": self.stats.last_latency_ms,
            "detected_dimension": self.stats.detected_dimension,
            "model_identifier": self.stats.model_identifier,
            "spec_confirmed": self.stats.spec_confirmed,
        }
