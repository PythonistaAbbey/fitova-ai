"""Relational model (subset implemented in Milestone 1/2; full ERD in docs/ARCHITECTURE.md)."""
from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import JSON, Boolean, DateTime, Float, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


def _uuid() -> str:
    return str(uuid.uuid4())


def _now() -> datetime:
    return datetime.now(timezone.utc)


class Base(DeclarativeBase):
    pass


class Tenant(Base):
    __tablename__ = "tenants"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    name: Mapped[str] = mapped_column(String(200))
    kind: Mapped[str] = mapped_column(String(32))  # individual_tailor | fashion_business | platform
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)


class User(Base):
    __tablename__ = "users"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    tenant_id: Mapped[str] = mapped_column(ForeignKey("tenants.id"), index=True)
    role: Mapped[str] = mapped_column(String(32))  # customer | tailor | business_admin | platform_admin
    display_name: Mapped[str] = mapped_column(String(200))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)


class ScanSession(Base):
    __tablename__ = "scan_sessions"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    tenant_id: Mapped[str] = mapped_column(ForeignKey("tenants.id"), index=True)
    customer_id: Mapped[str] = mapped_column(ForeignKey("users.id"), index=True)
    tailor_id: Mapped[str | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    capture_method: Mapped[str] = mapped_column(String(32))  # self_rotation | assisted_multi_angle
    # Customer's choice of upper-body girth set; never inferred from images, never tied to gender.
    upper_body_profile: Mapped[str] = mapped_column(String(8), default="both")  # chest | bust | both
    headwear_worn: Mapped[bool] = mapped_column(Boolean, default=False)  # e.g. hijab/headscarf: affects neck + vertex
    status: Mapped[str] = mapped_column(String(32), default="created")
    quality_status: Mapped[str | None] = mapped_column(String(32), nullable=True)
    engine_version: Mapped[str | None] = mapped_column(String(32), nullable=True)
    is_demonstration: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now, onupdate=_now)

    consents: Mapped[list[ConsentRecord]] = relationship(cascade="all, delete-orphan")
    videos: Mapped[list[VideoAsset]] = relationship(cascade="all, delete-orphan")
    calibrations: Mapped[list[CalibrationRecord]] = relationship(cascade="all, delete-orphan")
    quality_results: Mapped[list[QualityResult]] = relationship(cascade="all, delete-orphan")
    measurements: Mapped[list[BodyMeasurement]] = relationship(cascade="all, delete-orphan")


class ConsentRecord(Base):
    __tablename__ = "consent_records"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    scan_id: Mapped[str] = mapped_column(ForeignKey("scan_sessions.id", ondelete="CASCADE"), index=True)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"))
    consent_version: Mapped[str] = mapped_column(String(64))
    purposes: Mapped[list] = mapped_column(JSON)  # e.g. ["measurement", "share_with_tailor"]
    model_training: Mapped[bool] = mapped_column(Boolean, default=False)  # separate, explicit opt-in only
    adult_confirmed: Mapped[bool] = mapped_column(Boolean)
    granted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class VideoAsset(Base):
    __tablename__ = "video_assets"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    scan_id: Mapped[str] = mapped_column(ForeignKey("scan_sessions.id", ondelete="CASCADE"), index=True)
    storage_key: Mapped[str] = mapped_column(String(256))
    sha256: Mapped[str] = mapped_column(String(64))
    size_bytes: Mapped[int] = mapped_column(Integer)
    container: Mapped[str] = mapped_column(String(16))
    delete_after: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class CalibrationRecord(Base):
    __tablename__ = "calibration_records"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    scan_id: Mapped[str] = mapped_column(ForeignKey("scan_sessions.id", ondelete="CASCADE"), index=True)
    source: Mapped[str] = mapped_column(String(48))
    reference_name: Mapped[str] = mapped_column(String(64))  # "stature" or a registry measurement id
    reference_value_cm: Mapped[float] = mapped_column(Float)
    verified: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)


class QualityResult(Base):
    __tablename__ = "quality_results"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    scan_id: Mapped[str] = mapped_column(ForeignKey("scan_sessions.id", ondelete="CASCADE"), index=True)
    status: Mapped[str] = mapped_column(String(32))
    issues: Mapped[list] = mapped_column(JSON)
    stats: Mapped[dict] = mapped_column(JSON)
    thresholds_version: Mapped[str] = mapped_column(String(32))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)


class BodyMeasurement(Base):
    """Raw body measurement as produced by the engine. Never overwritten (corrections are separate rows)."""

    __tablename__ = "body_measurements"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    scan_id: Mapped[str] = mapped_column(ForeignKey("scan_sessions.id", ondelete="CASCADE"), index=True)
    definition_id: Mapped[str] = mapped_column(String(64))
    definition_version: Mapped[int] = mapped_column(Integer)
    value: Mapped[float | None] = mapped_column(Float, nullable=True)
    unit: Mapped[str] = mapped_column(String(8))
    method: Mapped[str] = mapped_column(String(64))
    status: Mapped[str] = mapped_column(String(32))
    status_reasons: Mapped[list] = mapped_column(JSON)
    uncertainty_95: Mapped[list | None] = mapped_column(JSON, nullable=True)
    uncertainty_basis: Mapped[str] = mapped_column(Text)
    calibration_grade: Mapped[str] = mapped_column(String(16))
    model_version: Mapped[str] = mapped_column(String(32))
    is_demonstration_data: Mapped[bool] = mapped_column(Boolean, default=False)
    corrections: Mapped[list[MeasurementCorrection]] = relationship(cascade="all, delete-orphan")
    __table_args__ = (UniqueConstraint("scan_id", "definition_id"),)


class MeasurementCorrection(Base):
    __tablename__ = "measurement_corrections"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    measurement_id: Mapped[str] = mapped_column(ForeignKey("body_measurements.id", ondelete="CASCADE"), index=True)
    corrected_value: Mapped[float | None] = mapped_column(Float, nullable=True)
    action: Mapped[str] = mapped_column(String(16))  # confirm | correct
    method: Mapped[str] = mapped_column(String(32))  # tape | visual_review
    reason: Mapped[str] = mapped_column(Text, default="")
    by_user_id: Mapped[str] = mapped_column(ForeignKey("users.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)


class IdempotencyKey(Base):
    __tablename__ = "idempotency_keys"
    key: Mapped[str] = mapped_column(String(128), primary_key=True)
    user_id: Mapped[str] = mapped_column(String(36), primary_key=True)
    resource_id: Mapped[str] = mapped_column(String(36))


class AuditLog(Base):
    """Access/action log. Holds identifiers only: no measurements, images or free text about the body."""

    __tablename__ = "audit_logs"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
    actor_id: Mapped[str] = mapped_column(String(36))
    tenant_id: Mapped[str] = mapped_column(String(36))
    action: Mapped[str] = mapped_column(String(64))
    target_type: Mapped[str] = mapped_column(String(32))
    target_id: Mapped[str] = mapped_column(String(36))
