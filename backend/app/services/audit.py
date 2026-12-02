"""Immutable governance audit log helper."""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Optional
import uuid

from ..database import DB


def log_audit(
    db: DB,
    *,
    actor: dict[str, Any],
    entity_type: str,
    entity_id: Optional[str],
    action: str,
    summary: str,
) -> None:
    db.execute(
        """
        INSERT INTO audit_logs (id, actor_name, actor_role, entity_type, entity_id, action, summary, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            str(uuid.uuid4()),
            actor.get("full_name", "System"),
            actor.get("role", "SYSTEM"),
            entity_type,
            entity_id,
            action,
            summary[:500],
            datetime.now(timezone.utc).isoformat(),
        ),
    )
