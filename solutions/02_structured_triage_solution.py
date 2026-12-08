#!/usr/bin/env python3
"""Reference solution — Module 2 (structured Pydantic triage)."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Literal

_ROOT = Path(__file__).resolve().parent.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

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
class StructuredTriageSchema(BaseModel):
    """Structured triage schema for Module 2."""

    item_type: Literal["bug", "pr_review", "feature_request", "incident"] = Field(
        ...,
        description="Ticket category.",
    )
    severity: Literal["P0_CRITICAL", "P1_HIGH", "P2_NORMAL"] = Field(
        ...,
        description="Priority bucket.",
    )
    affected_module: str = Field(
        ...,
        description="Likely module such as auth, payments, api, ui, database.",
    )
    summary: str = Field(..., description="One-sentence engineering summary.")
    suggested_action: str = Field(
        ...,
        description="Concrete next step for a developer.",
    )


def main() -> None:
    """Run Module 2 solution."""
    print("=" * 60)
    print(" MODULE 2 SOLUTION — Structured Triage")
    print("=" * 60)

    client = genai.Client(api_key=get_gemini_api_key())

    # TODO 2: Call generate_content with JSON mode and parse the result.
    response = client.models.generate_content(
        model=GEMINI_MODEL,
        contents=MESSY_BUG_REPORT,
        config=types.GenerateContentConfig(
            system_instruction=(
                "You are a Senior Engineering Triage Lead. "
                "Classify the ticket into the provided JSON schema. "
                "Prefer P0_CRITICAL for production payment or auth outages."
            ),
            response_mime_type="application/json",
            response_schema=StructuredTriageSchema,
            temperature=0.2,
        ),
    )
    result = response.parsed
    if result is None:
        result = StructuredTriageSchema.model_validate_json(response.text)

    print("\n--- Structured triage ---")
    print(result.model_dump_json(indent=2))
    print("\n✅ Module 2 solution finished.")


if __name__ == "__main__":
    main()
