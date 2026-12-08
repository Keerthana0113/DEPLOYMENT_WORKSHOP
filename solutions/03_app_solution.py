#!/usr/bin/env python3
"""Reference solution — Modules 3 & 4 (FastAPI + event-driven escalation)."""

from __future__ import annotations

import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parent.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

import uvicorn
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse

from core.event_handler import process_triage_event
from core.firebase_service import TicketStorage
from core.gemini_service import GitTriager
from core.schemas import TriageRequest, TriageResponse

_UI_PATH = _ROOT / "static" / "index.html"

app = FastAPI(
    title="GitTriage AI (Solution)",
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
        triage_result, cached = triager.triage_text(request.raw_text)

        # TODO 2: Save ticket — ticket_id, storage_backend = storage.save_ticket(...)
        ticket_id, storage_backend = storage.save_ticket(
            repository=request.repository,
            author=request.author,
            triage=triage_result,
            raw_text=request.raw_text,
        )

        # TODO 3: Escalate if needed, then return TriageResponse(...).
        event_triggered = process_triage_event(
            ticket_id=ticket_id,
            repository=request.repository,
            triage=triage_result,
        )
        return TriageResponse(
            ticket_id=ticket_id,
            repository=request.repository,
            author=request.author,
            triage=triage_result,
            storage_backend=storage_backend,
            event_triggered=event_triggered,
            cached=cached,
        )
    except HTTPException:
        raise
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=500, detail=str(exc)) from exc


if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8000, reload=False)
