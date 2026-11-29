<p align="center"><img src="brand/fitova-logo-preview.png" alt="FITOVA AI. Perfect Fit. Anywhere." width="600"></p>

# FITOVA AI

**Perfect Fit. Anywhere.** AI-powered remote body measurement and digital tailoring, by **Pristine Build**.
[fitovaai.com](https://fitovaai.com) (domain chosen; registration pending)

A customer of any gender records a short guided video on their phone, fully clothed (headscarf welcome). A tailor anywhere in the world receives
measurements where every value states its anatomical definition, method, calibration, and whether it is validated,
needs review, or must be measured by hand.

> **Status: Milestone 1–2 foundation.** The measurement engine's calibration, quality and geometry components work and
> are tested, but **no body measurements are produced end-to-end yet** (3D reconstruction is Milestone 4), and no
> measurement has been validated. FITOVA never shows placeholder measurements as real ones.

## Repository

| Path | What |
|---|---|
| `engine/` | `fitova_engine` Python package: registry, calibration, quality, pose, geometry, validation statistics |
| `backend/` | FastAPI service: scans, consent, upload, calibration evidence, quality processing, measurements API |
| `frontend/` | Next.js PWA: homepage, how it works, scan wizard with on-device MediaPipe guidance |
| `brand/` | Logo, icon, design tokens, printable ChArUco calibration sheet |
| `docs/` | [PRD](docs/PRD.md) · [Architecture](docs/ARCHITECTURE.md) · [AI feasibility](docs/AI_FEASIBILITY.md) · [Measurement definitions](docs/MEASUREMENT_DEFINITIONS.md) · [Validation protocol](docs/VALIDATION_PROTOCOL.md) · [Model licensing](docs/MODEL_LICENSING.md) · [Security & privacy](docs/SECURITY_AND_PRIVACY.md) · [Roadmap](docs/ROADMAP.md) · [Design system](docs/DESIGN_SYSTEM.md) |
| `scripts/` | Registry → docs generator, calibration sheet export |

## Quick start

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e "engine[dev,pose]" -e "backend[dev]" mapbox-earcut
pytest engine/tests backend/tests            # 60 tests; the MediaPipe test downloads the pose model
(cd backend && FITOVA_ENV=development FITOVA_DEV_SEED=1 uvicorn app.main:create_app --factory --reload)
# API docs: http://localhost:8000/docs

cd frontend && npm ci && node scripts/fetch-pose-model.mjs
npm test && npm run build && npm start      # http://localhost:3000 (camera needs localhost or HTTPS)
npm run e2e                                  # browser tests with a fake camera (PW_CHANNEL=chrome to use installed Chrome)
```

With Docker: `docker compose up --build` (API on :8000, PostgreSQL, Redis, MinIO).

Development auth: `Authorization: Bearer dev:<user_id>`. This works only when `FITOVA_ENV` is `development` or `test`.

## Scientific ground rules

1. A measurement is *production-ready* only if a passing validation record exists for that exact definition version,
   engine version and calibration source (`engine/fitova_engine/measurement.py`).
2. Uncertainty comes only from validation data. There are no invented confidence percentages.
3. Without sufficient scale calibration, no absolute measurement is returned.
4. A check that can't run is reported as `not_assessed` and fails closed.
5. Raw body measurements are never overwritten. Tailor corrections and garment allowances are separate records.

## Licensing note

SMPL/SMPL-X and models trained on them are **non-commercial** by default. See [MODEL_LICENSING.md](docs/MODEL_LICENSING.md).
This repository is proprietary to Pristine Build unless stated otherwise.
