#!/usr/bin/env python3
"""Reference solution — Module 1 (Gemini basics)."""

from __future__ import annotations

import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parent.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from google import genai
from google.genai import types

from core.config import GEMINI_MODEL, get_gemini_api_key

MESSY_BUG_REPORT = """
hey so like the login page is broken??? users keep getting kicked out
and someone said payments also exploded this morning. logs show 500s
from auth-service. not sure if related. pls help asap
""".strip()


def main() -> None:
    """Run Module 1 solution."""
    print("=" * 60)
    print(" MODULE 1 SOLUTION — Gemini Basics")
    print("=" * 60)

    # TODO 1: Create genai.Client(api_key=get_gemini_api_key()).
    client = genai.Client(api_key=get_gemini_api_key())

    # TODO 2: Set system_instruction, call generate_content, assign response.
    system_instruction = (
        "You are a technical triage assistant for a university engineering team. "
        "Read messy bug reports and reply with: (1) likely category, "
        "(2) severity guess, (3) affected module, and (4) one concrete next step. "
        "Keep the answer short and practical."
    )
    response = client.models.generate_content(
        model=GEMINI_MODEL,
        contents=MESSY_BUG_REPORT,
        config=types.GenerateContentConfig(
            system_instruction=system_instruction,
            temperature=0.3,
        ),
    )

    print("\n--- Gemini reply ---")
    print(response.text)
    print("\n✅ Module 1 solution finished.")


if __name__ == "__main__":
    main()
