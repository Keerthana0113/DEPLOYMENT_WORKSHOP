"""Gemini-powered triage service with a lightweight local response cache.

Why cache? Workshop demos re-submit the same payloads many times. A SHA-256
file cache (`cache.json`) returns identical answers instantly and protects
free-tier Gemini RPM/RPD quotas.
"""

from __future__ import annotations

import hashlib
import json
import logging
from pathlib import Path
from typing import Any

from google import genai
from google.genai import types

from core.config import CACHE_PATH, GEMINI_MODEL, get_gemini_api_key
from core.schemas import TriageResult

logger = logging.getLogger(__name__)

_SYSTEM_INSTRUCTION = """You are a Senior Engineering Triage Lead for a
university software team. Read messy GitHub issues, pull-request descriptions,
and incident notes. Return ONLY structured JSON matching the provided schema.

Classification rules:
- item_type: bug | pr_review | feature_request | incident
- severity: P0_CRITICAL (prod outage / data loss / auth or payments down),
  P1_HIGH (broken major path, no full outage), P2_NORMAL (typos, polish, nice-to-haves)
- affected_module: short label such as auth, payments, api, ui, database, or other
- summary: one crisp engineering sentence
- suggested_action: one concrete next step for a developer
- requires_immediate_escalation: true for P0 or anything that needs paging now
"""


class GitTriager:
    """Classify raw engineering text into a strict `TriageResult` via Gemini.

    Args:
        model_name: Gemini model id. Defaults to `GEMINI_MODEL` from `.env`.
        cache_path: Path to the local JSON response cache.
        client: Optional pre-built `genai.Client` (useful in unit tests).

    Example:
        >>> # triager = GitTriager()  # doctest: +SKIP
        >>> # result, cached = triager.triage_text("Login returns 500 in prod")  # doctest: +SKIP
    """

    def __init__(
        self,
        model_name: str | None = None,
        cache_path: Path | None = None,
        client: genai.Client | None = None,
    ) -> None:
        self.model_name = model_name or GEMINI_MODEL
        self.cache_path = cache_path or CACHE_PATH
        # Lazily validate the API key only when we first call Gemini.
        # This lets FastAPI start (and /health pass) before `.env` is ready.
        self._client = client

    @property
    def client(self) -> genai.Client:
        """Return the GenAI client, creating it on first use.

        Returns:
            A configured `genai.Client` instance.

        Raises:
            ConfigError: If `GEMINI_API_KEY` is missing when first needed.
        """
        if self._client is None:
            self._client = genai.Client(api_key=get_gemini_api_key())
        return self._client

    def triage_text(self, raw_text: str) -> tuple[TriageResult, bool]:
        """Triage raw text, using the local cache when possible.

        Args:
            raw_text: Unstructured issue, PR, or incident text.

        Returns:
            A `(TriageResult, cached)` tuple. `cached` is True when the answer
            was loaded from `cache.json` instead of calling Gemini.

        Raises:
            RuntimeError: If Gemini returns an unexpected empty / invalid payload
                after retries, or if rate limits keep failing.

        Example:
            >>> # result, cached = GitTriager().triage_text("UI typo on Settings")  # doctest: +SKIP
            >>> # result.severity in {"P0_CRITICAL", "P1_HIGH", "P2_NORMAL"}  # doctest: +SKIP
            True
        """
        cache_key = self._hash_text(raw_text)
        cached_payload = self._read_cache().get(cache_key)
        if cached_payload is not None:
            logger.info("Cache hit for triage payload (%s…)", cache_key[:8])
            return TriageResult.model_validate(cached_payload), True

        try:
            response = self.client.models.generate_content(
                model=self.model_name,
                contents=raw_text,
                config=types.GenerateContentConfig(
                    system_instruction=_SYSTEM_INSTRUCTION,
                    response_mime_type="application/json",
                    response_schema=TriageResult,
                    temperature=0.2,
                ),
            )
        except Exception as exc:  # noqa: BLE001 - surface clear, actionable errors
            message = str(exc).lower()
            if "429" in message or "resource_exhausted" in message or "rate" in message:
                raise RuntimeError(
                    "Gemini rate limit hit (HTTP 429). Wait ~30s, switch "
                    "GEMINI_MODEL to a lighter free-tier model, or reuse a "
                    "payload already stored in cache.json."
                ) from exc
            raise

        result = self._parse_response(response)
        self._write_cache_entry(cache_key, result.model_dump())
        return result, False

    def _parse_response(self, response: Any) -> TriageResult:
        """Convert a Gemini response into a validated `TriageResult`.

        Args:
            response: Raw response object from `generate_content`.

        Returns:
            A validated `TriageResult` instance.

        Raises:
            RuntimeError: If neither `parsed` nor JSON `text` can be validated.
        """
        # Prefer SDK-parsed objects when response_schema is set.
        if getattr(response, "parsed", None) is not None:
            parsed = response.parsed
            if isinstance(parsed, TriageResult):
                return parsed
            return TriageResult.model_validate(parsed)

        text = (getattr(response, "text", None) or "").strip()
        if not text:
            raise RuntimeError("Gemini returned an empty triage response.")
        return TriageResult.model_validate_json(text)

    @staticmethod
    def _hash_text(raw_text: str) -> str:
        """Return a stable SHA-256 hex digest for cache keys.

        Args:
            raw_text: Text used as the cache identity.

        Returns:
            Hex-encoded SHA-256 digest.
        """
        normalized = " ".join(raw_text.split())
        return hashlib.sha256(normalized.encode("utf-8")).hexdigest()

    def _read_cache(self) -> dict[str, Any]:
        """Load the on-disk cache, returning `{}` when missing or corrupt.

        Returns:
            Mapping of hash → serialized triage dict.
        """
        if not self.cache_path.exists():
            return {}
        try:
            return json.loads(self.cache_path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            logger.warning("Ignoring unreadable cache at %s", self.cache_path)
            return {}

    def _write_cache_entry(self, cache_key: str, payload: dict[str, Any]) -> None:
        """Persist one new triage result into `cache.json`.

        Args:
            cache_key: SHA-256 key for the payload.
            payload: JSON-serializable triage dictionary.
        """
        cache = self._read_cache()
        cache[cache_key] = payload
        self.cache_path.write_text(
            json.dumps(cache, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
