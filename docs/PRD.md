# FITOVA AI: Product Requirements Document

**Product:** FITOVA AI · **Tagline:** Perfect Fit. Anywhere. · **Company:** Pristine Build · **Domain:** fitovaai.com
**Status:** Draft v0.1 (Milestone 1) · **Owner:** Product · **Last updated:** 2026-11-29

## 1. Problem

Bespoke and made-to-measure tailoring depends on in-person tape measurement. Tailors lose international and remote
customers because they cannot measure them, and customers who self-measure produce inconsistent, often wrong numbers.
Existing smartphone body-measurement apps are mostly built for health and body-composition tracking, report errors of
several centimetres on trunk circumferences, and do not expose which measurements are reliable enough to cut cloth from
(see `AI_FEASIBILITY.md` §2).

## 2. Product vision

FITOVA AI lets a customer record a short guided video on a phone, without undressing, and gives a tailor a
professional measurement report in which **every value states how it was obtained, how reliable it is, and whether a
human must confirm it.** Accuracy, reproducibility, privacy and garment fit come before visual polish.

## 3. Product family (platform must accommodate all; built in this order)

| Product | Scope | Milestone |
|---|---|---|
| **Fitova Scan** | Guided capture, quality assistant, calibration, measurement engine | M2–M4 |
| **Fitova Studio** | Tailor workspace: review, 3D viewer, corrections, approval, customers, orders | M5–M6 |
| **Fitova Fit** | Garment templates, fit preferences, ease/allowance rule engine | M5 |
| **Fitova Pattern** | Pattern-construction allowances and export to pattern CAD | post-M10 |
| **Fitova Connect** | Secure customer invitations, sharing, messaging between customer and tailor | M6 |
| **Fitova Enterprise** | Fashion businesses: multi-tailor, templates, staff permissions, exports, white label | M8 |
| **Fitova API** | Measurement API for partners | M8 |

Each product is a bounded module (see `ARCHITECTURE.md` §3); they share identity, tenancy, consent and the measurement registry.

## 4. Users and account types

| Account | Core jobs |
|---|---|
| **Customer** | Profile; capture/upload scan; review measurements; choose tailor; receive requests; choose garment styles; approve sharing; manage and delete data |
| **Tailor** (women and men, independent or in a business) | Professional profile; invite customers by secure link; receive reports; review 3D model; request specific measurements; confirm/correct AI values; configure allowances; manage orders and customer records |
| **Fashion business** | Manage tailors and staff permissions; customer database; standard garment templates; order progress; export |
| **Administrator** (Pristine Build) | Accounts and subscriptions; processing infrastructure; model versions; security monitoring; anonymised operational analytics only |

Initial launch is restricted to consenting adults (18+).

## 4a. Inclusive by design (women and men, as tailors and as customers)

FITOVA must work equally well for women and men, both as tailors and as customers.

- **No gender field is needed to get measured.** Measurement sets come from the **garment template** and the customer's
  **upper-body profile**: bust-based, chest-based, or both. The customer chooses, never the system.
- **FITOVA never infers sex or gender from images**, in line with the no-body-classification rule.
- **The measurement registry is neutral.** Every definition is available to everyone, and categories use anatomical
  names ("bust and bodice", not "womenswear").
- **Garment templates span womenswear, menswear and unisex traditions** (abaya, iro and buba, dresses, skirts, agbada,
  thobe, suits and more) without gating them by gender.
- **Capture guidance respects modesty:** fully clothed, hijab or headscarf welcome (flagged so neck and height
  measurements get tailor confirmation), solo capture with no helper needed, or a helper of the customer's choosing.
- **Tailor personas include women and men.** Business accounts can route customers to a tailor of their preferred
  gender where that matters culturally (M6, Fitova Connect).
- **Validation** recruits balanced numbers of women and men, and reports error separately for each (see
  `VALIDATION_PROTOCOL.md` §3).
- **3D avatars** are neutral and non-photorealistic. The viewer shows the customer's own fitted shape, never a default
  male or female template presented as the customer.

## 5. Key user journeys

1. **Tailor invites customer** → customer opens link → consent screen (versioned) → capture instructions → guided capture with live feedback → calibration (height and/or printed sheet, optional tape values) → upload → quality result → measurements (with statuses) → customer approves sharing → tailor reviews, corrects, approves → report.
2. **Customer self-initiates** → same capture flow → keeps profile → later shares with any tailor.
3. **Repeat scan** → system compares to previous scan → flags materially different measurements for verification.
4. **Specialised capture** → tailor requests e.g. bent-arm pose for sleeve, or tape for rise → customer completes only that step.

## 6. Functional requirements (summary; detail per milestone in `ROADMAP.md`)

- **Capture:** Method A self-rotation (static phone, customer turns, 20–40 s, to be optimised experimentally); Method B assisted multi-angle. Additional poses: bent-arm, seated (manual items). Mobile, tablet, desktop browser (PWA first).
- **Live assistant:** detects out-of-frame head/feet, lighting, blur, camera motion, multiple people, occlusion, arm position, distance changes, view coverage, missing calibration; text + optional multilingual audio guidance. Scans failing blocking checks are not accepted for production use.
- **Calibration:** known height (self-reported vs verified), printed ChArUco sheet on the floor (ground-plane metrology), native depth (ARKit/ARCore, native apps), tape-assisted. Calibration grade A/B/C/insufficient. No absolute measurements without sufficient calibration.
- **Pipeline:** Stages 1–6 as in `ARCHITECTURE.md` §5.
- **Measurements:** the 66 definitions in `MEASUREMENT_DEFINITIONS.md` plus tailor-defined custom measurements. Not all are obtainable from one capture; feasibility tiers are explicit.
- **Garment templates:** African (Agbada, Senator, Kaftan, Buba & Sokoto, Aso Ebi, Iro & Buba, Dashiki), Middle Eastern/Islamic (Thobe, Jubbah, Abaya, Jalabiya, Kurta, Shalwar Kameez), Western (suit, blazer, shirt, trousers, jeans, dress, skirt, jacket, polo), specialised (school/corporate uniforms, wedding, sportswear, workwear). Each defines mandatory/optional/manual-verification measurements, lengths, fit category, ease, fabric adjustments, tailor rules.
- **Fit/allowances:** slim, regular, relaxed, oversized, traditional loose, custom; rule engine over garment, body, fabric stretch/thickness, preference, mobility, construction. **Raw body, allowance, finished-garment and pattern allowances are stored separately; raw values are never overwritten.**
- **3D viewer:** Three.js; rotate/zoom/views; landmarks; measurement overlays; low-confidence highlighting; scan comparison; placement review. Neutral non-photorealistic avatar; the viewer always labels whether it shows a fitted mesh, an approximate reconstruction or an illustrative model.
- **Reports:** PDF and CSV; cm and inches; statuses; manual items; fit preferences; finished garment dims; notes; approval; version.
- **Commercial:** free trial, pay-per-scan, tailor and business subscriptions, enterprise, white label, API; test-mode payments first; configurable pricing; multi-currency; metric/imperial.

## 7. Measurement output contract (non-negotiable)

Every measurement carries: value, unit, anatomical definition (id + version), method, status, uncertainty (only if
validated), calibration source and grade, scan quality status, model/engine version, manual verification status, and
a demonstration-data flag.

| Status | Meaning | Rule (implemented in `engine/fitova_engine/measurement.py`) |
|---|---|---|
| **Production-ready** | Meets experimentally validated acceptance criteria | Passing validation record for this definition version + engine version + calibration sources, grade A/B calibration, scan quality "pass", not demo data |
| **Review required** | Possibly usable; tailor must confirm | Value estimated, but any production condition unmet |
| **Rescan or manual measurement required** | Insufficient evidence | Manual-first definition, failed quality, insufficient calibration, or engine could not estimate. **No value is shown.** |

Confidence is never expressed as an invented percentage. Until the validation study (`VALIDATION_PROTOCOL.md`) passes
for a measurement, its best possible status is *review required*.

## 8. Non-functional requirements

- **Accuracy:** provisional engineering targets (not claims) in `VALIDATION_PROTOCOL.md` §7. No accuracy marketing before validation.
- **Privacy & security:** `SECURITY_AND_PRIVACY.md`. Explicit consent, encryption, tenant isolation, raw video auto-deletion (default 72 h, configurable, disclosed), no training on scans without separate opt-in, no facial recognition/identity inference/attractiveness scoring.
- **Performance (targets):** live assistant ≥ 10 fps on a mid-range 2023 phone; quality result < 60 s after upload; full reconstruction < 5 min on GPU worker.
- **Accessibility:** WCAG 2.2 AA; audio guidance; large touch targets; reduced-motion support.
- **Internationalisation:** English first; Arabic (RTL), French, Hausa, Yoruba, Malay planned; all guidance strings keyed.

## 9. Out of scope (for now)

Children's scanning; body composition or health inferences; facial recognition; virtual try-on rendering; garment pattern
generation (Fitova Pattern is later); in-store hardware scanners.

## 10. Success metrics

- Validated measurements: count of definitions reaching production-ready per garment template.
- Garment fitting success rate (first fitting needs no major alteration) in pilot tailors.
- Scan completion rate and first-attempt pass rate of the quality assistant.
- Tailor correction rate per measurement (drives engine improvement).

## 11. Open questions

1. Primary launch markets (Nigeria, Malaysia, GCC, UK/EU?) determine legal review order and languages.
2. Commercial body model: license SMPL-X via Meshcapade, adopt an Apache-licensed model, or build our own from licensed scans (see `MODEL_LICENSING.md`).
3. Pilot tailors and validation partners (university anthropometry lab with a 3D body scanner).
4. Name clearance for "FITOVA" (trademark/domain search in progress separately).
