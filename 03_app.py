#!/usr/bin/env python3
"""Modules 3 & 4 — FastAPI triage API + event-driven escalation.

Endpoints: GET /, /health, /tickets, /docs
Complete POST /triage: classify → save → escalate → respond.
"""

from __future__ import annotations

from pathlib import Path

import uvicorn
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse

from core.event_handler import process_triage_event
from core.firebase_service import TicketStorage
from core.gemini_service import GitTriager
from core.schemas import TriageRequest, TriageResponse, TriageResult

_UI_PATH = Path(__file__).resolve().parent / "static" / "index.html"

app = FastAPI(
    title="GitTriage AI",
    description="Automated PR & Issue Triage Engine",
    version="1.0.0",
)

triager = GitTriager()
storage = TicketStorage()


@app.get("/")
def root() -> FileResponse:
    """Serve the triage UI (calls POST /triage)."""
    return FileResponse(_UI_PATH)


@app.get("/health")
def health() -> dict[str, str]:
    """Liveness check."""
    return {"status": "ok"}


@app.get("/tickets")
def list_tickets() -> dict:
    """List saved tickets."""
    return {"tickets": storage.list_tickets()}


@app.post("/triage", response_model=TriageResponse)
def triage_endpoint(request: TriageRequest) -> TriageResponse:
    """Classify, persist, and optionally escalate an incoming ticket."""
    try:
        # TODO 1: Classify with Gemini — triage_result, cached = triager.triage_text(...)
        triage_result: TriageResult | None = None
        cached: bool = False

        if triage_result is None:
            raise HTTPException(
                status_code=501,
                detail="TODO 1 incomplete: call triager.triage_text(request.raw_text).",
            )

        # TODO 2: Save ticket — ticket_id, storage_backend = storage.save_ticket(...)
        ticket_id: str | None = None
        storage_backend = None

        if ticket_id is None or storage_backend is None:
            raise HTTPException(
                status_code=501,
                detail="TODO 2 incomplete: call storage.save_ticket(...).",
            )

        # TODO 3: Escalate if needed, then return TriageResponse(...).
        # event_triggered = process_triage_event(ticket_id, request.repository, triage_result)
        raise HTTPException(
            status_code=501,
            detail=(
                "TODO 3 incomplete: call process_triage_event(...) "
                "and return TriageResponse(...)."
            ),
        )
    except HTTPException:
        raise
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=500, detail=str(exc)) from exc


if __name__ == "__main__":
    uvicorn.run("03_app:app", host="127.0.0.1", port=8000, reload=True)
