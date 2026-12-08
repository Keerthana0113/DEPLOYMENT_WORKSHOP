"""Ticket persistence with Firestore + automatic local JSON fallback.

If `firebase-credentials.json` is missing or invalid, tickets are written to
`local_tickets.json` so the API keeps working without Firebase setup.
"""

from __future__ import annotations

import json
import logging
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Literal

from core.config import FIREBASE_CREDENTIALS_PATH, LOCAL_TICKETS_PATH, PROJECT_ROOT
from core.schemas import TriageResult

logger = logging.getLogger(__name__)

StorageBackend = Literal["firestore", "local_json_fallback"]


class TicketStorage:
    """Save triage tickets to Firestore, or fall back to a local JSON file.

    Args:
        credentials_path: Relative or absolute path to a Firebase service-account
            JSON file. Defaults to `FIREBASE_CREDENTIALS_PATH` from `.env`.
        local_path: Path used when Firestore is unavailable.

    Example:
        >>> storage = TicketStorage()
        >>> # ticket_id, backend = storage.save_ticket(...)  # doctest: +SKIP
    """

    def __init__(
        self,
        credentials_path: str | None = None,
        local_path: Path | None = None,
    ) -> None:
        self.credentials_path = Path(
            credentials_path or FIREBASE_CREDENTIALS_PATH
        )
        if not self.credentials_path.is_absolute():
            self.credentials_path = PROJECT_ROOT / self.credentials_path
        self.local_path = local_path or LOCAL_TICKETS_PATH
        self._firestore = None
        self._backend: StorageBackend = "local_json_fallback"
        self._try_init_firebase()

    def _try_init_firebase(self) -> None:
        """Initialize Firebase Admin if credentials exist; never crash the app."""
        if not self.credentials_path.exists():
            print(
                f"[GitTriage] No Firebase credentials at {self.credentials_path}. "
                "Using local_tickets.json fallback."
            )
            return

        try:
            import firebase_admin
            from firebase_admin import credentials, firestore

            if not firebase_admin._apps:  # pylint: disable=protected-access
                cred = credentials.Certificate(str(self.credentials_path))
                firebase_admin.initialize_app(cred)
            self._firestore = firestore.client()
            self._backend = "firestore"
            print("[GitTriage] Firebase/Firestore connected.")
        except Exception as exc:  # noqa: BLE001 - fallback is intentional
            print(
                f"[GitTriage] Firebase init failed ({exc}). "
                "Falling back to local_tickets.json."
            )
            self._firestore = None
            self._backend = "local_json_fallback"

    def save_ticket(
        self,
        repository: str,
        author: str,
        triage: TriageResult,
        raw_text: str,
    ) -> tuple[str, StorageBackend]:
        """Persist a triaged ticket and return `(ticket_id, storage_backend)`.

        Args:
            repository: Owning repository (`org/name`).
            author: Reporter or PR author.
            triage: Structured Gemini triage result.
            raw_text: Original unstructured ticket text.

        Returns:
            Tuple of the new ticket id and the backend used
            (`"firestore"` or `"local_json_fallback"`).

        Example:
            >>> # storage = TicketStorage()
            >>> # tid, backend = storage.save_ticket(
            >>> #     "org/api", "dev", triage, "crash on login"
            >>> # )  # doctest: +SKIP
        """
        ticket_id = f"ticket_{uuid.uuid4().hex[:12]}"
        record: dict[str, Any] = {
            "ticket_id": ticket_id,
            "repository": repository,
            "author": author,
            "raw_text": raw_text,
            "triage": triage.model_dump(),
            "created_at": datetime.now(timezone.utc).isoformat(),
        }

        if self._firestore is not None:
            try:
                self._firestore.collection("triage_tickets").document(ticket_id).set(
                    record
                )
                return ticket_id, "firestore"
            except Exception as exc:  # noqa: BLE001
                print(
                    f"[GitTriage] Firestore write failed ({exc}). "
                    "Saving to local_tickets.json instead."
                )

        self._append_local(record)
        return ticket_id, "local_json_fallback"

    def list_tickets(self) -> list[dict[str, Any]]:
        """Return recently saved tickets for the `GET /tickets` endpoint.

        Returns:
            A list of ticket dictionaries (newest first when possible).
        """
        if self._firestore is not None:
            try:
                docs = (
                    self._firestore.collection("triage_tickets")
                    .limit(50)
                    .stream()
                )
                return [doc.to_dict() for doc in docs]
            except Exception as exc:  # noqa: BLE001
                logger.warning("Firestore list failed: %s", exc)

        return self._read_local()

    def _append_local(self, record: dict[str, Any]) -> None:
        """Append one ticket to the local JSON array file.

        Args:
            record: Ticket dictionary to append.
        """
        tickets = self._read_local()
        tickets.append(record)
        self.local_path.write_text(
            json.dumps(tickets, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
        print(f"[GitTriage] Saved ticket {record['ticket_id']} → {self.local_path}")

    def _read_local(self) -> list[dict[str, Any]]:
        """Load local tickets, returning `[]` if the file is missing/invalid.

        Returns:
            List of ticket dictionaries.
        """
        if not self.local_path.exists():
            return []
        try:
            data = json.loads(self.local_path.read_text(encoding="utf-8"))
            return data if isinstance(data, list) else []
        except (json.JSONDecodeError, OSError):
            return []
