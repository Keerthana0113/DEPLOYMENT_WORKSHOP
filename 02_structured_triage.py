#!/usr/bin/env python3
"""Module 2 — Structured JSON triage with Pydantic.

Force Gemini to return validated JSON using response_mime_type + response_schema.
"""

from __future__ import annotations

from typing import Literal

from google import genai
from google.genai import types
from pydantic import BaseModel, Field

from core.config import GEMINI_MODEL, get_gemini_api_key

MESSY_BUG_REPORT = """
PROD incident: checkout fails with payment_intent_create errors.
Auth latency also spiking. Customers cannot complete purchases.
""".strip()


# TODO 1: Add fields to StructuredTriageSchema:
# item_type, severity, affected_module, summary, suggested_action
# (see core/schemas.py TriageResult for the Literal / Field pattern).
class StructuredTriageSchema(BaseModel):
    """Structured triage schema for Module 2."""

    pass


def main() -> None:
    """Run Module 2."""
    print("=" * 60)
    print(" MODULE 2 — Structured Triage (Pydantic + JSON schema)")
    print("=" * 60)

    if not StructuredTriageSchema.model_fields:
        raise SystemExit("TODO 1 incomplete: add the five schema fields.")

    client = genai.Client(api_key=get_gemini_api_key())

    # TODO 2: Call generate_content with JSON mode and parse the result.
    # Set response_mime_type="application/json", response_schema=StructuredTriageSchema.
    # Then: result = response.parsed
    response = None
    result = None

    if response is None or result is None:
        raise SystemExit(
            "TODO 2 incomplete: call generate_content and set result = response.parsed."
        )

    print("\n--- Structured triage ---")
    if hasattr(result, "model_dump_json"):
        print(result.model_dump_json(indent=2))
    else:
        print(result)
    print("\n✅ Module 2 complete. Next: python 03_app.py")


if __name__ == "__main__":
    main()
