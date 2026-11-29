"""DEVELOPMENT ONLY: create a clearly labelled demo tenant and users for local testing."""
from __future__ import annotations

from sqlalchemy.orm import Session

from .db.models import Tenant, User


def seed(db: Session) -> None:
    if db.get(Tenant, "demo-tenant"):
        return
    db.add(Tenant(id="demo-tenant", name="DEMO Atelier (development data)", kind="individual_tailor"))
    db.add_all([
        User(id="demo-customer", tenant_id="demo-tenant", role="customer", display_name="DEMO Customer"),
        User(id="demo-tailor", tenant_id="demo-tenant", role="tailor", display_name="DEMO Tailor"),
    ])
    db.commit()
