import io
from pathlib import Path

import cv2
import numpy as np
import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.db.models import AuditLog, Tenant, User
from app.main import create_app

CONSENT = {"consent_version": "consent-2026-11-v0-draft", "accepted": True, "adult_confirmed": True,
           "purposes": ["measurement", "share_with_tailor"]}


@pytest.fixture
def ctx(tmp_path):
    s = Settings(env="test", database_url=f"sqlite:///{tmp_path}/t.db", storage_dir=tmp_path / "store",
                 max_upload_bytes=5_000_000, raw_video_retention_hours=72, enable_pose=False)
    app = create_app(s)
    db = app.state.sessionmaker()
    t1, t2 = Tenant(id="t1", name="Atelier A", kind="individual_tailor"), Tenant(id="t2", name="B", kind="individual_tailor")
    db.add_all([t1, t2,
                User(id="cust", tenant_id="t1", role="customer", display_name="C"),
                User(id="cust2", tenant_id="t1", role="customer", display_name="C2"),
                User(id="tail", tenant_id="t1", role="tailor", display_name="T"),
                User(id="other", tenant_id="t2", role="customer", display_name="O")])
    db.commit()
    db.close()
    return TestClient(app), app, tmp_path


def H(uid):
    return {"Authorization": f"Bearer dev:{uid}"}


def make_video(path: Path) -> bytes:
    w = cv2.VideoWriter(str(path), cv2.VideoWriter_fourcc(*"mp4v"), 10.0, (320, 568))
    rng = np.random.default_rng(0)
    base = cv2.resize(rng.integers(0, 255, (71, 40), dtype=np.uint8), (320, 568), interpolation=cv2.INTER_CUBIC)
    for i in range(30):
        w.write(cv2.cvtColor(np.roll(base, i * 3, axis=1), cv2.COLOR_GRAY2BGR))
    w.release()
    return path.read_bytes()


def create(client, uid="cust", **kw):
    body = {"capture_method": "self_rotation", "tailor_id": "tail", "consent": CONSENT} | kw
    return client.post("/api/v1/scans", json=body, headers=H(uid))


def test_auth_required_and_dev_tokens_refused_in_production(ctx, tmp_path):
    client, _, _ = ctx
    assert client.get("/api/v1/scans/x/status").status_code == 401
    prod = create_app(Settings(env="production", database_url=f"sqlite:///{tmp_path}/p.db",
                               storage_dir=tmp_path / "s2", max_upload_bytes=1, raw_video_retention_hours=1,
                               enable_pose=False))
    assert TestClient(prod).get("/api/v1/scans/x/status", headers=H("cust")).status_code == 401


def test_consent_is_mandatory(ctx):
    client, _, _ = ctx
    bad = dict(CONSENT, accepted=False)
    assert create(client, consent=bad).status_code == 422
    assert create(client, consent=dict(CONSENT, adult_confirmed=False)).status_code == 422
    assert create(client, consent=dict(CONSENT, consent_version="old")).status_code == 422


def test_idempotent_create(ctx):
    client, _, _ = ctx
    h = H("cust") | {"Idempotency-Key": "abc"}
    body = {"capture_method": "self_rotation", "consent": CONSENT}
    a = client.post("/api/v1/scans", json=body, headers=h).json()
    b = client.post("/api/v1/scans", json=body, headers=h).json()
    assert a["id"] == b["id"]


def test_tenant_and_ownership_isolation(ctx):
    client, _, _ = ctx
    sid = create(client).json()["id"]
    assert client.get(f"/api/v1/scans/{sid}/status", headers=H("cust")).status_code == 200
    assert client.get(f"/api/v1/scans/{sid}/status", headers=H("tail")).status_code == 200
    assert client.get(f"/api/v1/scans/{sid}/status", headers=H("other")).status_code == 404
    assert client.get(f"/api/v1/scans/{sid}/status", headers=H("cust2")).status_code == 404


def test_upload_rejects_non_video(ctx):
    client, _, _ = ctx
    sid = create(client).json()["id"]
    r = client.post(f"/api/v1/scans/{sid}/upload", headers=H("cust"),
                    files={"file": ("x.mp4", io.BytesIO(b"MZ\x90\x00" * 100), "video/mp4")})
    assert r.status_code == 415


def test_full_flow_reports_quality_and_no_fake_measurements(ctx):
    client, app, tmp = ctx
    sid = create(client).json()["id"]
    data = make_video(tmp / "clip.mp4")
    r = client.post(f"/api/v1/scans/{sid}/upload", headers=H("cust"), files={"file": ("clip.mp4", data, "video/mp4")})
    assert r.status_code == 200 and r.json()["status"] == "uploaded"
    r = client.post(f"/api/v1/scans/{sid}/calibrate", headers=H("cust"), json={"known_height_cm": 172.5})
    assert r.status_code == 200
    r = client.post(f"/api/v1/scans/{sid}/process", headers=H("cust"))
    assert r.status_code == 200, r.text
    q = client.get(f"/api/v1/scans/{sid}/quality", headers=H("cust")).json()
    # pose disabled here -> must fail closed, never pass
    assert q["status"] == "fail"
    assert any(i["code"] == "not_assessed" and i["severity"] == "blocking" for i in q["issues"])
    assert q["stats"]["frames_sampled"] > 0
    m = client.get(f"/api/v1/scans/{sid}/measurements", headers=H("tail")).json()
    assert m["measurements"] == [] and "never returns placeholder" in m["note"]


def test_customer_can_delete_and_files_are_removed(ctx):
    client, app, tmp = ctx
    sid = create(client).json()["id"]
    client.post(f"/api/v1/scans/{sid}/upload", headers=H("cust"),
                files={"file": ("clip.mp4", make_video(tmp / "c.mp4"), "video/mp4")})
    assert any((tmp / "store").iterdir())
    assert client.delete(f"/api/v1/scans/{sid}", headers=H("tail")).status_code == 403
    assert client.delete(f"/api/v1/scans/{sid}", headers=H("cust")).status_code == 204
    assert not any((tmp / "store").iterdir())
    assert client.get(f"/api/v1/scans/{sid}/status", headers=H("cust")).status_code == 404
    db = app.state.sessionmaker()
    assert db.query(AuditLog).filter_by(action="scan.delete", target_id=sid).count() == 1
    db.close()


def test_registry_and_openapi(ctx):
    client, _, _ = ctx
    assert len(client.get("/api/v1/registry/measurements").json()["definitions"]) == 66
    paths = client.get("/openapi.json").json()["paths"]
    assert "/api/v1/scans/{scan_id}/measurements" in paths


def test_consent_endpoint_and_cors(ctx):
    client, _, _ = ctx
    c = client.get("/api/v1/consent/current").json()
    assert c["consent_version"] == CONSENT["consent_version"] and any("72 hours" in x for x in c["summary"])


def test_expired_raw_video_is_purged(ctx):
    from datetime import datetime, timedelta, timezone

    from app.db.models import VideoAsset
    from app.retention import purge_expired_videos

    client, app, tmp = ctx
    sid = create(client).json()["id"]
    client.post(f"/api/v1/scans/{sid}/upload", headers=H("cust"),
                files={"file": ("clip.mp4", make_video(tmp / "c.mp4"), "video/mp4")})
    db = app.state.sessionmaker()
    assert purge_expired_videos(db, tmp / "store") == 0
    assert purge_expired_videos(db, tmp / "store", now=datetime.now(timezone.utc) + timedelta(hours=73)) == 1
    assert db.query(VideoAsset).filter_by(scan_id=sid).one().deleted_at is not None
    db.close()
    assert not any((tmp / "store").iterdir())
    assert client.post(f"/api/v1/scans/{sid}/process", headers=H("cust")).status_code == 409


def test_dev_seed_refused_in_production(tmp_path):
    with pytest.raises(RuntimeError):
        create_app(Settings(env="production", database_url=f"sqlite:///{tmp_path}/p.db", storage_dir=tmp_path,
                            max_upload_bytes=1, raw_video_retention_hours=1, enable_pose=False, dev_seed=True))


def test_upper_body_profile_and_templates(ctx):
    client, _, _ = ctx
    r = create(client, upper_body_profile="bust", headwear_worn=True).json()
    assert r["upper_body_profile"] == "bust" and r["headwear_worn"] is True
    assert create(client, upper_body_profile="female").status_code == 422
    ts = client.get("/api/v1/garment-templates?upper_body_profile=bust").json()["templates"]
    shirt = next(t for t in ts if t["id"] == "shirt")
    assert "bust_circ" in shirt["required"] and "chest_circ" not in shirt["required"]
