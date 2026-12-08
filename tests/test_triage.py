"""Fast unit tests for GitTriage AI (mocked Gemini — zero API quota)."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path
from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

# Project root on sys.path so `import core` works under pytest.
_ROOT = Path(__file__).resolve().parent.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from core.event_handler import process_triage_event
from core.gemini_service import GitTriager
from core.schemas import TriageRequest, TriageResult


def test_triage_request_rejects_short_text() -> None:
    """Pydantic should reject `raw_text` shorter than 5 characters."""
    with pytest.raises(ValidationError):
        TriageRequest(raw_text="hi")


def test_p0_critical_triggers_escalation(capsys: pytest.CaptureFixture[str]) -> None:
    """P0_CRITICAL results must flip the event-handler to True and print a banner."""
    triage = TriageResult(
        item_type="incident",
        severity="P0_CRITICAL",
        affected_module="auth",
        summary="Production auth outage",
        suggested_action="Page on-call and check auth-service logs",
        requires_immediate_escalation=True,
    )

    triggered = process_triage_event(
        ticket_id="ticket_test123",
        repository="org/core-service",
        triage=triage,
    )

    assert triggered is True
    captured = capsys.readouterr().out
    assert "IMMEDIATE ESCALATION" in captured
    assert "ticket_test123" in captured


def test_health_endpoint_with_mocked_gemini(tmp_path: Path) -> None:
    """GET /health should return ok; Gemini client is mocked so no quota is used."""
    mock_client = MagicMock()
    # Prove the triager can be constructed with a fake client (no network).
    triager = GitTriager(client=mock_client, cache_path=tmp_path / "cache.json")
    assert triager.client is mock_client
    mock_client.models.generate_content.assert_not_called()

    app_path = _ROOT / "03_app.py"
    spec = importlib.util.spec_from_file_location("gittriage_app", app_path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    client = TestClient(module.app)
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
