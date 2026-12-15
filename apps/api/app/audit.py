"""Audit logging helper."""

from __future__ import annotations

from sqlalchemy.orm import Session

from app.models import AuditLog


def audit(db: Session, action: str, user_id: int | None = None, workspace_id: int | None = None,
          detail: str = "", ip: str | None = None) -> None:
    db.add(AuditLog(user_id=user_id, workspace_id=workspace_id, action=action, detail=detail, ip=ip))
