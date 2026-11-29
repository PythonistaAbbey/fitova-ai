# FITOVA AI: Roadmap and Milestone Status

Status legend: ✅ done · 🟡 in progress · ⬜ not started. Every milestone needs: an implementation plan, acceptance
criteria, unit, integration and E2E tests, documented decisions and limitations, an updated README, and meaningful commits.

| # | Milestone | Status | Acceptance criteria (summary) |
|---|---|---|---|
| 1 | Research and architecture | 🟡 drafts complete | PRD, feasibility, definitions, licensing, architecture, privacy threat model reviewed by owner; ISO 8559-1 purchased and definitions verified; licensing items marked [verify] resolved |
| 2 | Working capture application | 🟡 engine + API done; PWA next | PWA with guided capture, live on-device feedback, upload, server pose + segmentation + quality gate; E1/E2/E4 experiments done; first-attempt pass rate measured |
| 3 | Calibration and linear measurements | 🟡 calibration core done | ChArUco sheet + height + tape calibration end-to-end; E3 and E5 experiments; linear measurements on a mannequin and P0 participants with error report |
| 4 | 3D reconstruction engine | ⬜ (geometry primitives ready) | Method A silhouette slices end-to-end; body model licence decision; Method B fit; A/B cross-check; circumference error report on P0 |
| 5 | Tailoring intelligence | ⬜ | Garment templates (27 listed), fit categories, allowance rule engine; raw/allowance/finished stored separately; tailor correction and approval |
| 6 | Customer and tailor platform | ⬜ | OIDC auth, MFA, invitations, dashboards, customer management, PDF/CSV reports, rate limiting, malware scanning, Alembic migrations |
| 7 | Scientific validation | ⬜ | P1 pilot and P2 independent study per `VALIDATION_PROTOCOL.md`; validation notebook; statistical accuracy report; ValidationRecords issued |
| 8 | Commercial infrastructure | ⬜ | Subscriptions (test-mode payments), pricing config, monitoring, staging/prod, backups/DR, SBOM and licence gate |
| 9 | Native mobile integration | ⬜ | iOS ARKit / Android ARCore depth capture evaluated and integrated where it improves validated accuracy |
| 10 | Production release | ⬜ | Only features meeting documented accuracy, reliability, security and privacy criteria; production readiness checklist signed off |

## Done in this checkpoint (2026-11-29)

- Engine package `fitova_engine`: measurement registry (66 definitions, versioned), scale calibration with
  inverse-variance combination, conflict detection and grading, ChArUco sheet generation, detection, pose and
  ground-plane height metrology, frame metrics (sharpness, exposure, camera shift), frame and capture quality gate
  with coded guidance, MediaPipe pose adapter with yaw and orientation bins, video sampling and redundancy removal,
  tape-equivalent circumference from mesh sections and from multi-view silhouette widths (Cauchy), linear and angle
  helpers, status classification gated on validation records, repeat-scan comparison, validation statistics
  (Bland–Altman with CIs, TEM, ICC, repeatability coefficient, subgroups). 44 tests.
- Backend: FastAPI with consent-gated scan creation, idempotency, upload validation, calibration evidence, synchronous
  quality processing, measurement read and correction (non-destructive), deletion, tenant isolation, audit log.
  8 tests.
- Brand: FITOVA AI logo and icon (SVG), design system.

## Done in checkpoint 2 (2026-11-29)

- `frontend/`: Next.js 16 PWA with the FITOVA design system. Homepage, How it works, Privacy, and a scan wizard:
  consent → preparation (inclusive guidance, bust- or chest-based profile, headwear flag, capture method) →
  calibration (height in cm or ft/in, verified flag, printable sheet marked as in testing) → guided capture
  (MediaPipe running on-device, live coded guidance matching the server, 8-sector rotation ring, optional voice
  guidance, auto-stop when coverage is complete) → upload → server quality result → deletion.
- Backend: consent endpoint, CORS, dev seed (development only), automatic raw-video purge after the retention
  period, upper-body profile and headwear on scans, garment-templates endpoint, robust decoding of browser-recorded WebM.
- Engine: gender-neutral registry v0.2.0 (aliases, neutral categories) and 27 draft garment templates chosen by
  garment, not gender.
- Tests: 60 Python, 13 frontend unit, 2 end-to-end in real Chrome with a fake camera.

## Next checkpoint

1. Real-person capture trials (consented adults, women and men) to tune the quality thresholds (experiments E1, E2, E4).
2. Background worker queue (Redis) so processing doesn't block the API.
3. Stage 4 Method A prototype: silhouette widths per height level across yaw → Cauchy circumferences, tested on
   synthetic renders of known shapes and then a mannequin.

## Known limitations (current)

- No measurements are produced end-to-end yet (Stage 4 not implemented). The API states this explicitly.
- Development auth only, with no malware scanning, so do not expose the API publicly.
- Quality thresholds are provisional. Shadow and loose upper-garment detection are reported as `not_assessed`.
- Loose lower garments are detected from whether the legs show as separate silhouettes at knee and mid-shin height. Merged at the knee (skirt, dress, robe, wide trousers): hip, seat, thigh and knee girths, inseam and rise become manual (tape). Merged at the shin too (floor-length robe, maxi skirt): calf and ankle girths as well. Lengths stay automatic. Single-frame camera-drift spikes are ignored; a move must persist for two samples. Unstable tracking (no person or several people in >10% of frames) blocks the scan.
- Pose detection has only been exercised on synthetic inputs in automated tests. A consented real capture test set
  is needed.
- Registry definitions are paraphrased and not yet verified against ISO 8559-1.
