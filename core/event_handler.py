"""Event-driven escalation hooks for critical triage results.

After Gemini classifies a ticket, this module reacts to P0 / escalation flags
with a terminal banner and an optional webhook POST.
"""

from __future__ import annotations

import logging

import requests

from core.config import ALERT_WEBHOOK_URL
from core.schemas import TriageResult

logger = logging.getLogger(__name__)


def process_triage_event(
    ticket_id: str,
    repository: str,
    triage: TriageResult,
) -> bool:
    """Fire an automated escalation when the triage result is critical.

    Triggers when `triage.severity == "P0_CRITICAL"` **or**
    `triage.requires_immediate_escalation` is True. Prints a clear banner in
    the terminal and optionally POSTs JSON to `ALERT_WEBHOOK_URL`.

    Args:
        ticket_id: Persisted ticket identifier.
        repository: Repository that owns the ticket.
        triage: Structured triage decision from Gemini.

    Returns:
        True if an escalation event was triggered; otherwise False.

    Raises:
        None. Webhook failures are logged and do not crash the API.

    Example:
        >>> from core.schemas import TriageResult
        >>> result = TriageResult(
        ...     item_type="incident",
        ...     severity="P0_CRITICAL",
        ...     affected_module="auth",
        ...     summary="Auth outage",
        ...     suggested_action="Page on-call",
        ...     requires_immediate_escalation=True,
        ... )
        >>> process_triage_event("ticket_demo", "org/core-service", result)
        True
    """
    should_escalate = (
        triage.severity == "P0_CRITICAL" or triage.requires_immediate_escalation
    )
    if not should_escalate:
        return False

    banner = f"""
╔════════════════════════════════════════════════════════════╗
║  🚨  GITTRIAGE AI — IMMEDIATE ESCALATION REQUIRED          ║
╠════════════════════════════════════════════════════════════╣
║  Ticket     : {ticket_id:<47}                              ║
║  Repository : {repository:<47}                             ║
║  Severity   : {triage.severity:<47}                        ║
║  Module     : {triage.affected_module:<47}                 ║
║  Summary    : {triage.summary[:47]:<47}                    ║
║  Action     : {triage.suggested_action[:47]:<47}           ║
╚════════════════════════════════════════════════════════════╝
"""
    print(banner)

    if ALERT_WEBHOOK_URL:
        payload = {
            "ticket_id": ticket_id,
            "repository": repository,
            "severity": triage.severity,
            "affected_module": triage.affected_module,
            "summary": triage.summary,
            "suggested_action": triage.suggested_action,
            "requires_immediate_escalation": triage.requires_immediate_escalation,
        }
        try:
            response = requests.post(
                ALERT_WEBHOOK_URL,
                json=payload,
                timeout=5,
            )
            response.raise_for_status()
            print(f"[GitTriage] Alert webhook delivered → {ALERT_WEBHOOK_URL}")
        except requests.RequestException as exc:
            logger.warning("Alert webhook failed: %s", exc)
            print(f"[GitTriage] Alert webhook failed ({exc}); banner still shown.")

    return True
