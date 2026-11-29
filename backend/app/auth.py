"""Authentication and authorisation.

DEVELOPMENT STUB: ``Authorization: Bearer dev:<user_id>`` is accepted only when
FITOVA_ENV is development/test. It is refused in every other environment. Real
authentication (OIDC, MFA for privileged roles, expiring tokens) lands in Milestone 6.
"""
from __future__ import annotations

from dataclasses import dataclass

from fastapi import Depends, HTTPException, Request
from sqlalchemy.orm import Session

from .db.models import ScanSession, User


@dataclass(frozen=True)
class Principal:
    user_id: str
    tenant_id: str
    role: str


def get_db(request: Request):
    db = request.app.state.sessionmaker()
    try:
        yield db
    finally:
        db.close()


def current_principal(request: Request, db: Session = Depends(get_db)) -> Principal:
    settings = request.app.state.settings
    header = request.headers.get("authorization", "")
    if not header.lower().startswith("bearer "):
        raise HTTPException(401, "missing bearer token")
    token = header[7:].strip()
    if token.startswith("dev:"):
        if not settings.dev_auth_enabled:
            raise HTTPException(401, "development tokens are disabled in this environment")
        user = db.get(User, token[4:])
        if user is None:
            raise HTTPException(401, "unknown user")
        return Principal(user.id, user.tenant_id, user.role)
    raise HTTPException(401, "unsupported token")


def load_scan_for(db: Session, p: Principal, scan_id: str, write: bool = False) -> ScanSession:
    """Tenant-isolated scan lookup. Returns 404 (not 403) to avoid leaking existence."""
    scan = db.get(ScanSession, scan_id)
    if scan is None or scan.tenant_id != p.tenant_id:
        raise HTTPException(404, "scan not found")
    if p.role == "customer" and scan.customer_id != p.user_id:
        raise HTTPException(404, "scan not found")
    if p.role == "tailor" and scan.tailor_id != p.user_id:
        raise HTTPException(404, "scan not found")
    if write and p.role not in ("customer", "tailor", "business_admin"):
        raise HTTPException(403, "role cannot modify scans")
    return scan
