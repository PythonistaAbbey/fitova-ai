from __future__ import annotations

from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Literal

from fastapi import APIRouter, Depends, File, Header, HTTPException, Request, UploadFile, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from fitova_engine.registry import load_registry
from fitova_engine.registry.templates import load_templates

from ..auth import Principal, current_principal, get_db, load_scan_for
from ..db.models import (
    AuditLog, BodyMeasurement, CalibrationRecord, ConsentRecord, IdempotencyKey, MeasurementCorrection,
    QualityResult, ScanSession, VideoAsset,
)
from ..processing import STAGES, run_quality
from ..retention import purge_expired_videos
from ..uploads import store_upload

router = APIRouter(prefix="/api/v1")


def audit(db: Session, p: Principal, action: str, ttype: str, tid: str) -> None:
    db.add(AuditLog(actor_id=p.user_id, tenant_id=p.tenant_id, action=action, target_type=ttype, target_id=tid))


# ---------- schemas
class ConsentIn(BaseModel):
    consent_version: str
    accepted: bool
    adult_confirmed: bool
    purposes: list[Literal["measurement", "share_with_tailor"]] = Field(min_length=1)
    model_training: bool = False


class ScanCreate(BaseModel):
    capture_method: Literal["self_rotation", "assisted_multi_angle"]
    upper_body_profile: Literal["chest", "bust", "both"] = "both"
    headwear_worn: bool = False
    tailor_id: str | None = None
    consent: ConsentIn


class ScanOut(BaseModel):
    id: str
    status: str
    capture_method: str
    upper_body_profile: str
    headwear_worn: bool
    quality_status: str | None
    is_demonstration: bool


class TapeIn(BaseModel):
    measurement_id: str
    value_cm: float = Field(gt=0, lt=300)


class CalibrateIn(BaseModel):
    known_height_cm: float | None = Field(default=None, ge=90, le=250)
    height_verified: bool = False
    tape_measurements: list[TapeIn] = []


class CorrectionIn(BaseModel):
    action: Literal["confirm", "correct"]
    corrected_value: float | None = Field(default=None, gt=0, lt=300)
    method: Literal["tape", "visual_review"]
    reason: str = Field(default="", max_length=500)


def _out(s: ScanSession) -> ScanOut:
    return ScanOut(id=s.id, status=s.status, capture_method=s.capture_method,
                   upper_body_profile=s.upper_body_profile, headwear_worn=s.headwear_worn, quality_status=s.quality_status,
                   is_demonstration=s.is_demonstration)


# ---------- endpoints
@router.post("/scans", status_code=status.HTTP_201_CREATED, response_model=ScanOut)
def create_scan(body: ScanCreate, request: Request, p: Principal = Depends(current_principal),
                db: Session = Depends(get_db), idempotency_key: str | None = Header(default=None)):
    if p.role != "customer":
        raise HTTPException(403, "only customers create their own scans")
    settings = request.app.state.settings
    c = body.consent
    if not (c.accepted and c.adult_confirmed):
        raise HTTPException(422, "explicit informed consent and adult confirmation are required before capture")
    if c.consent_version != settings.consent_version:
        raise HTTPException(422, f"consent version must be {settings.consent_version}")
    if idempotency_key:
        prior = db.get(IdempotencyKey, (idempotency_key, p.user_id))
        if prior:
            return _out(db.get(ScanSession, prior.resource_id))
    scan = ScanSession(tenant_id=p.tenant_id, customer_id=p.user_id, tailor_id=body.tailor_id,
                       capture_method=body.capture_method, upper_body_profile=body.upper_body_profile,
                       headwear_worn=body.headwear_worn)
    db.add(scan)
    db.flush()
    db.add(ConsentRecord(scan_id=scan.id, user_id=p.user_id, consent_version=c.consent_version,
                         purposes=c.purposes, model_training=c.model_training, adult_confirmed=True))
    if idempotency_key:
        db.add(IdempotencyKey(key=idempotency_key, user_id=p.user_id, resource_id=scan.id))
    audit(db, p, "scan.create", "scan", scan.id)
    db.commit()
    return _out(scan)


@router.post("/scans/{scan_id}/upload", response_model=ScanOut)
def upload(scan_id: str, request: Request, file: UploadFile = File(...),
           p: Principal = Depends(current_principal), db: Session = Depends(get_db)):
    scan = load_scan_for(db, p, scan_id, write=True)
    if p.user_id != scan.customer_id:
        raise HTTPException(403, "only the scanned customer uploads their video")
    if any(c.revoked_at for c in scan.consents):
        raise HTTPException(409, "consent revoked")
    s = request.app.state.settings
    try:
        key, sha, size, container = store_upload(file.file, s.storage_dir, s.max_upload_bytes)
    except ValueError as e:
        raise HTTPException(415 if "type" in str(e) else 413, str(e))
    db.add(VideoAsset(scan_id=scan.id, storage_key=key, sha256=sha, size_bytes=size, container=container,
                      delete_after=datetime.now(timezone.utc) + timedelta(hours=s.raw_video_retention_hours)))
    scan.status = "uploaded"
    audit(db, p, "scan.upload", "scan", scan.id)
    db.commit()
    return _out(scan)


@router.post("/scans/{scan_id}/calibrate")
def calibrate(scan_id: str, body: CalibrateIn, p: Principal = Depends(current_principal),
              db: Session = Depends(get_db)):
    """Store calibration *evidence*. The scale factor itself is computed during reconstruction."""
    scan = load_scan_for(db, p, scan_id, write=True)
    reg = load_registry()
    if body.known_height_cm is None and not body.tape_measurements:
        raise HTTPException(422, "provide a known height or at least one tape measurement")
    if body.known_height_cm is not None:
        src = "known_height_verified" if body.height_verified else "known_height_self_reported"
        db.add(CalibrationRecord(scan_id=scan.id, source=src, reference_name="stature",
                                 reference_value_cm=body.known_height_cm, verified=body.height_verified))
    for t in body.tape_measurements:
        try:
            reg.get(t.measurement_id)
        except KeyError:
            raise HTTPException(422, f"unknown measurement id {t.measurement_id}")
        db.add(CalibrationRecord(scan_id=scan.id, source="tape_measurement", reference_name=t.measurement_id,
                                 reference_value_cm=t.value_cm, verified=False))
    audit(db, p, "scan.calibrate", "scan", scan.id)
    db.commit()
    return {"scan_id": scan.id, "calibration_records": len(scan.calibrations),
            "note": "Self-reported values are treated as unverified (maximum calibration grade C)."}


@router.post("/scans/{scan_id}/process")
def process(scan_id: str, request: Request, p: Principal = Depends(current_principal), db: Session = Depends(get_db)):
    s = request.app.state.settings
    purge_expired_videos(db, s.storage_dir)
    scan = load_scan_for(db, p, scan_id, write=True)
    live = [v for v in scan.videos if v.deleted_at is None]
    if not live:
        raise HTTPException(409, "no video uploaded (or it has passed its retention period)")
    path = Path(s.storage_dir) / live[-1].storage_key
    try:
        q = run_quality(path, bool(scan.calibrations), scan.capture_method == "self_rotation", s.enable_pose)
    except ValueError as e:
        scan.status = "failed"
        db.commit()
        raise HTTPException(422, f"video could not be processed: {e}")
    db.add(QualityResult(scan_id=scan.id, status=q["status"], issues=q["issues"], stats=q["stats"],
                         thresholds_version=q["thresholds_version"]))
    scan.quality_status = q["status"]
    scan.engine_version = q["stats"]["engine_version"]
    scan.status = "quality_assessed"
    audit(db, p, "scan.process", "scan", scan.id)
    db.commit()
    return {"scan_id": scan.id, "status": scan.status, "quality_status": q["status"]}


@router.get("/scans/{scan_id}/status")
def scan_status(scan_id: str, p: Principal = Depends(current_principal), db: Session = Depends(get_db)):
    scan = load_scan_for(db, p, scan_id)
    return {"scan_id": scan.id, "status": scan.status, "quality_status": scan.quality_status, "stages": STAGES}


@router.get("/scans/{scan_id}/quality")
def scan_quality(scan_id: str, p: Principal = Depends(current_principal), db: Session = Depends(get_db)):
    scan = load_scan_for(db, p, scan_id)
    if not scan.quality_results:
        raise HTTPException(404, "scan not processed yet")
    q = max(scan.quality_results, key=lambda r: r.created_at)
    return {"status": q.status, "issues": q.issues, "stats": q.stats, "thresholds_version": q.thresholds_version}


@router.get("/scans/{scan_id}/measurements")
def scan_measurements(scan_id: str, p: Principal = Depends(current_principal), db: Session = Depends(get_db)):
    scan = load_scan_for(db, p, scan_id)
    audit(db, p, "measurements.read", "scan", scan.id)
    db.commit()
    items = [{
        "id": m.id, "definition_id": m.definition_id, "definition_version": m.definition_version,
        "value": m.value, "unit": m.unit, "method": m.method, "status": m.status,
        "status_reasons": m.status_reasons, "uncertainty_95": m.uncertainty_95,
        "uncertainty_basis": m.uncertainty_basis, "calibration_grade": m.calibration_grade,
        "model_version": m.model_version, "is_demonstration_data": m.is_demonstration_data,
        "corrections": [{"action": c.action, "value": c.corrected_value, "method": c.method,
                         "by": c.by_user_id, "at": c.created_at.isoformat()} for c in m.corrections],
    } for m in scan.measurements]
    note = None
    if not items:
        note = ("No measurements: the 3D reconstruction and measurement stages are not implemented yet. "
                "FITOVA never returns placeholder values.")
    return {"scan_id": scan.id, "measurements": items, "note": note}


@router.patch("/measurements/{measurement_id}")
def correct_measurement(measurement_id: str, body: CorrectionIn, p: Principal = Depends(current_principal),
                        db: Session = Depends(get_db)):
    m = db.get(BodyMeasurement, measurement_id)
    if m is None:
        raise HTTPException(404, "measurement not found")
    load_scan_for(db, p, m.scan_id, write=True)
    if p.role not in ("tailor", "business_admin"):
        raise HTTPException(403, "only tailors confirm or correct measurements")
    if body.action == "correct" and body.corrected_value is None:
        raise HTTPException(422, "corrected_value required")
    db.add(MeasurementCorrection(measurement_id=m.id, corrected_value=body.corrected_value, action=body.action,
                                 method=body.method, reason=body.reason, by_user_id=p.user_id))
    audit(db, p, f"measurement.{body.action}", "measurement", m.id)
    db.commit()
    return {"measurement_id": m.id, "original_value": m.value, "action": body.action,
            "corrected_value": body.corrected_value}


@router.delete("/scans/{scan_id}", status_code=204)
def delete_scan(scan_id: str, request: Request, p: Principal = Depends(current_principal),
                db: Session = Depends(get_db)):
    scan = load_scan_for(db, p, scan_id, write=True)
    if p.role != "customer" or p.user_id != scan.customer_id:
        raise HTTPException(403, "only the customer can delete their scan")
    storage = Path(request.app.state.settings.storage_dir)
    for v in scan.videos:
        (storage / v.storage_key).unlink(missing_ok=True)
    audit(db, p, "scan.delete", "scan", scan.id)
    db.delete(scan)
    db.commit()


CONSENT_SUMMARY = [
    "FITOVA uses your video only to check scan quality and estimate body measurements for tailoring.",
    "Your measurements are shared only with the tailor you choose. You can delete your scan at any time.",
    "Raw video is deleted automatically within {hours} hours of upload.",
    "Your scan is never used to train AI models unless you separately opt in.",
    "No facial recognition, identity inference or body scoring is performed.",
]


@router.get("/consent/current")
def consent_current(request: Request):
    s = request.app.state.settings
    return {"consent_version": s.consent_version, "purposes": ["measurement", "share_with_tailor"],
            "summary": [x.format(hours=s.raw_video_retention_hours) for x in CONSENT_SUMMARY],
            "raw_video_retention_hours": s.raw_video_retention_hours}


@router.get("/garment-templates")
def garment_templates(upper_body_profile: Literal["chest", "bust", "both"] = "both"):
    ts = load_templates()
    return {"templates_version": ts.templates_version, "status": ts.status, "principle": ts.principle,
            "templates": [t.model_dump() | {"required": t.required(upper_body_profile),
                                            "needs_manual_verification": t.needs_manual_verification(upper_body_profile)}
                          for t in ts.templates]}


@router.get("/registry/measurements")
def registry():
    reg = load_registry()
    return {"registry_version": reg.registry_version, "status": reg.status,
            "definitions": [d.model_dump() for d in reg.definitions]}
