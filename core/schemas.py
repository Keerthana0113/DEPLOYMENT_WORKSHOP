"""Pydantic v2 models for GitTriage AI triage requests and responses.

These schemas do two jobs:
1. Validate client input before it reaches Gemini.
2. Force Gemini to return strict, typed JSON via `response_schema`.
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class TriageRequest(BaseModel):
    """Incoming GitHub-style issue or pull-request text to triage.

    Attributes:
        raw_text: Messy human-written bug report, PR description, or incident note.
        repository: Owning repository in `org/name` form.
        author: GitHub username of the reporter.
    """

    raw_text: str = Field(
        ...,
        min_length=5,
        description="Raw issue, PR, or incident text that needs triage.",
    )
    repository: str = Field(
        default="org/core-service",
        description="Repository name in org/repo format.",
    )
    author: str = Field(
        default="dev-user",
        description="Author or reporter username.",
    )


class TriageResult(BaseModel):
    """Structured engineering triage decision produced by Gemini.

    Attributes:
        item_type: High-level classification of the ticket.
        severity: Priority bucket used by the on-call event handler.
        affected_module: Likely subsystem (auth, payments, api, ui, database, ...).
        summary: One-sentence engineering summary.
        suggested_action: Concrete next step for the developer or on-call engineer.
        requires_immediate_escalation: True when humans must be paged immediately.
    """

    item_type: Literal["bug", "pr_review", "feature_request", "incident"] = Field(
        ...,
        description="Ticket category: bug, pr_review, feature_request, or incident.",
    )
    severity: Literal["P0_CRITICAL", "P1_HIGH", "P2_NORMAL"] = Field(
        ...,
        description="Priority: P0_CRITICAL, P1_HIGH, or P2_NORMAL.",
    )
    affected_module: str = Field(
        ...,
        description="Likely module, e.g. auth, payments, api, ui, or database.",
    )
    summary: str = Field(
        ...,
        description="One-sentence engineering summary of the ticket.",
    )
    suggested_action: str = Field(
        ...,
        description="Concrete next step a developer should take.",
    )
    requires_immediate_escalation: bool = Field(
        ...,
        description="True if this must page on-call immediately.",
    )


class TriageResponse(BaseModel):
    """API response returned by `POST /triage` after storage + event handling.

    Attributes:
        ticket_id: Unique id assigned by Firestore or the local JSON fallback.
        repository: Repository from the original request.
        author: Author from the original request.
        triage: Structured Gemini triage result.
        storage_backend: Where the ticket was persisted.
        event_triggered: Whether the escalation webhook / banner fired.
        cached: Whether the Gemini result came from the local SHA-256 cache.
    """

    ticket_id: str = Field(..., description="Persisted ticket identifier.")
    repository: str = Field(..., description="Repository that owns the ticket.")
    author: str = Field(..., description="Reporter or PR author.")
    triage: TriageResult = Field(..., description="Structured triage result.")
    storage_backend: Literal["firestore", "local_json_fallback"] = Field(
        ...,
        description="Storage used: firestore or local_json_fallback.",
    )
    event_triggered: bool = Field(
        ...,
        description="True when a P0 / escalation event was triggered.",
    )
    cached: bool = Field(
        ...,
        description="True when the Gemini response was served from cache.json.",
    )
