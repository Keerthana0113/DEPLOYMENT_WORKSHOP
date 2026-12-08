#!/usr/bin/env python3
"""Module 1 — Gemini API basics.

Goal: send a messy bug report to Gemini and print a plain-text triage reply.
Initialize the Google GenAI client and craft a short system instruction.
"""

from __future__ import annotations

from google import genai
from google.genai import types

from core.config import GEMINI_MODEL, get_gemini_api_key

MESSY_BUG_REPORT = """
hey so like the login page is broken??? users keep getting kicked out
and someone said payments also exploded this morning. logs show 500s
from auth-service. not sure if related. pls help asap
""".strip()


def main() -> None:
    """Run the Module 1 exercise."""
    print("=" * 60)
    print(" MODULE 1 — Gemini Basics")
    print("=" * 60)

    # TODO 1: Create genai.Client(api_key=get_gemini_api_key()).
    client = None

    if client is None:
        raise SystemExit("TODO 1 incomplete: create the Gemini client.")

    # TODO 2: Set system_instruction, call generate_content, assign response.
    # Use model=GEMINI_MODEL, contents=MESSY_BUG_REPORT, temperature=0.3.
    system_instruction = None
    response = None

    if system_instruction is None or response is None:
        raise SystemExit(
            "TODO 2 incomplete: set system_instruction and call generate_content."
        )

    print("\n--- Gemini reply ---")
    print(response.text)
    print("\n✅ Module 1 complete. Next: python 02_structured_triage.py")


if __name__ == "__main__":
    main()
