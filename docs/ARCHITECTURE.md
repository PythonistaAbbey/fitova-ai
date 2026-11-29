# FITOVA AI: System Architecture

Status: Draft v0.1 (Milestone 1). Diagrams are Mermaid and render on GitHub.

## 1. Principles

1. **Measurement engine first.** The CV/geometry engine is a standalone Python package (`engine/`) with no web
   dependencies, testable against analytic ground truth.
2. **Fail closed.** A check that cannot run is reported (`not_assessed`), never silently passed. Missing evidence
   means no value, not a guessed value.
3. **Model-agnostic body representation.** No pipeline stage hard-codes a specific parametric body model; commercial
   licensing decides which one is plugged in (`MODEL_LICENSING.md`).
4. **Raw data is immutable.** Engine outputs, tailor corrections, allowances and finished garment dimensions are
   separate records.
5. **Privacy by design.** Minimise raw video lifetime, process on device where practical, isolate tenants.

## 2. System context

```mermaid
flowchart LR
  C[Customer phone / browser PWA] -- guided capture, on-device pose preview --> API
  T[Tailor / business web app: Fitova Studio] --> API
  API[FastAPI service] --> PG[(PostgreSQL)]
  API --> OBJ[(Encrypted S3-compatible storage: temporary raw video)]
  API --> Q[[Redis queue]]
  Q --> W[CPU workers: Stage 1-3 quality, pose, segmentation]
  Q --> G[GPU workers: Stage 4-6 reconstruction and measurement]
  W --> OBJ
  G --> OBJ
  W --> PG
  G --> PG
  ADM[Admin console] --> API
  API --> PAY[Payments provider: test mode]
```

## 3. Modules (bounded contexts)

| Module | Product | Owns |
|---|---|---|
| identity & tenancy | all | users, tenants, roles, MFA, sessions |
| consent | all | consent versions, grants, revocations |
| scan | Fitova Scan | scan sessions, video assets, calibration evidence, quality results |
| engine | Fitova Scan | `fitova_engine` package (stateless) |
| measurement | Fitova Scan/Studio | body measurements, corrections, approvals, repeat-scan comparison, registry |
| fit | Fitova Fit | garment templates, fit preferences, allowance rules, garment measurements |
| studio | Fitova Studio | customers, orders, reports, 3D viewer |
| connect | Fitova Connect | invitations, sharing grants, notifications |
| enterprise & billing | Fitova Enterprise | businesses, staff permissions, subscriptions, pricing config |
| public api | Fitova API | API keys, quotas, webhooks |
| validation | internal | validation studies, records, model versions |

## 4. Repository layout

```
fitova-ai/
  engine/        Python package fitova_engine (CV, calibration, geometry, quality, validation stats)
  backend/       FastAPI app (API, DB models, processing orchestration)
  frontend/      Next.js PWA: marketing pages, scan wizard, on-device guidance (lib/guidance.ts mirrors the engine)
  brand/         Logo and icon (SVG masters)
  docs/          PRD, architecture, feasibility, definitions, validation, licensing, security, roadmap, design system
  scripts/       Utilities (registry docs generation, calibration sheet export)
  .github/       CI workflows
```

## 5. Processing pipeline

```mermaid
flowchart TD
  U[Upload: magic-byte check, size limit, hash, malware scan*] --> S1
  S1[Stage 1 Preprocess: decode, orientation, sample ~4 fps, drop redundant, blur/exposure] --> S2
  S2[Stage 2 Pose: MediaPipe Pose Landmarker, yaw estimate, orientation bins] --> S3
  S3[Stage 3 Segmentation: person mask, failure detection] --> QG{Quality gate: blocking issues?}
  QG -- yes --> RJ[Reject with guidance; no measurements]
  QG -- no --> CAL[Calibration: scale estimates, consistency check, grade]
  CAL -- insufficient --> RJ2[No absolute measurements]
  CAL --> S4[Stage 4 Reconstruction: A silhouette slices + B parametric mesh fit]
  S4 --> S5[Stage 5 Mesh processing: orientation, planes, sections, landmarks]
  S5 --> S6[Stage 6 Measurement extraction per registry definition]
  S6 --> ST[Status classification vs validation records]
  ST --> DB[(Body measurements, immutable)]
```
`*` malware scanning is a Milestone 6 item; until then uploads are restricted to the dev environment.

**Implemented now:** upload validation, Stage 1, Stage 2 (MediaPipe adapter, tested with the real model), Stage 3 via
MediaPipe pose segmentation masks, frame/capture quality gate, scale combination and grading, ChArUco floor-plane
metrology, circumference primitives (mesh section and multi-view Cauchy), linear primitives, status classification,
validation statistics. **Not implemented:** Stage 4 reconstruction and end-to-end Stage 6, so the API produces no
measurements yet, and says so.

### 5.1 Stage 4 strategy (two independent methods that cross-check)

**Method A: silhouette slice integration (licence-free baseline).** In a self-rotation video the camera is static and
the body turns. At a given body height *z* (cm, after calibration), each frame gives the silhouette width w(θ) at the
body's current yaw θ. By Cauchy's formula the perimeter of the convex hull of the cross-section equals
∫₀^π w(θ)dθ, and the convex hull perimeter is exactly what a tape measures, because the tape bridges concavities.
This needs no learned body model. Requirements: yaw per frame (pose + silhouette tracking), consistent height levels
(a calibrated vertical axis), and angular coverage with gaps of 30° or less. Known error sources are clothing
thickness, arms overlapping the torso in side views, perspective, and sway. The validation study quantifies each.

**Method B: parametric mesh fitting.** A commercially licensed parametric body model is fitted to multi-view
silhouettes, 2D landmarks, the scale constraint, temporal smoothness and shape priors. It provides surface paths
(shoulder, rise, sleeve) and landmark-anchored levels that Method A cannot. Candidate models and licences are covered
in `MODEL_LICENSING.md`.

If A and B disagree beyond a validated threshold for a measurement, it is downgraded to *review required*.

### 5.2 Scale

Scale estimates (height, ChArUco ground plane, native depth, tape) are combined by inverse-variance weighting in log
space. Pairwise disagreement > 3σ makes the calibration **insufficient** rather than averaged. A floor-plane ChArUco
sheet is used instead of a marker held near the body, because a marker gives correct scale only at its own depth.

## 6. Data model (ERD)

```mermaid
erDiagram
  TENANT ||--o{ USER : has
  TENANT ||--o{ FASHION_BUSINESS_SETTINGS : configures
  USER ||--o| CUSTOMER_PROFILE : may_have
  USER ||--o| TAILOR_PROFILE : may_have
  USER ||--o{ SCAN_SESSION : "customer of"
  SCAN_SESSION ||--|{ CONSENT_RECORD : requires
  SCAN_SESSION ||--o{ VIDEO_ASSET : has
  SCAN_SESSION ||--o{ CALIBRATION_RECORD : has
  SCAN_SESSION ||--o{ SCAN_QUALITY_RESULT : has
  SCAN_SESSION ||--o| BODY_MODEL : produces
  BODY_MODEL ||--o{ ANATOMICAL_LANDMARK : has
  SCAN_SESSION ||--o{ BODY_MEASUREMENT : produces
  MEASUREMENT_DEFINITION ||--o{ BODY_MEASUREMENT : defines
  BODY_MEASUREMENT ||--o{ MEASUREMENT_CORRECTION : "reviewed by"
  BODY_MEASUREMENT ||--o| MEASUREMENT_UNCERTAINTY : "validated by"
  MODEL_VERSION ||--o{ BODY_MEASUREMENT : computed_by
  MODEL_VERSION ||--o{ VALIDATION_RECORD : evaluated_in
  MEASUREMENT_DEFINITION ||--o{ VALIDATION_RECORD : evaluated_in
  GARMENT_TEMPLATE ||--o{ FITTING_PREFERENCE : uses
  ORDER ||--|| GARMENT_TEMPLATE : for
  ORDER ||--|| SCAN_SESSION : based_on
  ORDER ||--o{ GARMENT_MEASUREMENT : has
  BODY_MEASUREMENT ||--o{ GARMENT_MEASUREMENT : "+ allowance ="
  TENANT ||--o{ SUBSCRIPTION : pays
  USER ||--o{ AUDIT_LOG : acts
```

Implemented in `backend/app/db/models.py` so far: tenants, users, scan sessions, consent records, video assets,
calibration records, quality results, body measurements, measurement corrections, idempotency keys, audit logs.
Migrations: Alembic from Milestone 6 (development uses `create_all`).

## 7. API (v1)

OpenAPI is generated by FastAPI at `/openapi.json` and `/docs`.

| Endpoint | State |
|---|---|
| `POST /api/v1/scans` (consent required, Idempotency-Key) | implemented |
| `POST /api/v1/scans/{id}/upload` | implemented (local storage; signed S3 URLs in M6) |
| `POST /api/v1/scans/{id}/calibrate` | implemented (stores evidence) |
| `POST /api/v1/scans/{id}/process` | implemented, synchronous quality stages (queue in M3) |
| `GET /api/v1/scans/{id}/status`, `/quality`, `/measurements` | implemented |
| `PATCH /api/v1/measurements/{id}` | implemented (correction rows, original kept) |
| `DELETE /api/v1/scans/{id}` | implemented (files + rows; audit keeps identifiers only) |
| `GET /api/v1/registry/measurements` | implemented |
| `GET /api/v1/scans/{id}/model`, `POST /scans/{id}/approve`, `/reports`, `/customer-invitations`, `/orders` | planned M4–M6 |

Cross-cutting: tenant isolation (404 on foreign resources), role checks, idempotent creation. Planned for M6: OIDC
authentication, MFA for privileged roles, rate limiting, and request signing for the public API.

## 8. Deployment

Hostnames on `fitovaai.com`: `app.` (PWA), `api.` (API), `docs.` (OpenAPI docs). Staging uses `staging-app.` / `staging-api.`.
Containers for API and workers, PostgreSQL, Redis, and S3-compatible storage (MinIO in dev). The frontend deploys to
Vercel or an equivalent host. GPU workers run on a separate autoscaled pool. The environments are dev, staging and
production, with separate credentials and buckets. CI runs on GitHub Actions (lint and tests on every push; image
build on main). See `docker-compose.yml`.

## 9. Architecture decision records

| # | Decision | Rationale |
|---|---|---|
| ADR-1 | Python engine as an independent package | Testable science core; reusable by workers, notebooks, API |
| ADR-2 | No SMPL/SMPL-X in the commercial path without a commercial licence | MPI licence is non-commercial |
| ADR-3 | Silhouette-slice (Cauchy) circumference as the first reconstruction method | Licence-free, interpretable, directly tape-equivalent; provides a cross-check for mesh methods |
| ADR-4 | Ground-plane ChArUco instead of "marker near body" | Correct metric scale requires known geometry, not same-image pixel ratios |
| ADR-5 | Production status gated on validation records keyed by definition version and engine version | Prevents unvalidated claims; any model change requires re-validation |
| ADR-6 | Browser PWA first, native apps when depth capture is needed | Reach first; ARKit/ARCore depth needs native |
| ADR-7 | Synchronous processing in dev, queue-based workers from M3 | Simplicity now; scalability later |
