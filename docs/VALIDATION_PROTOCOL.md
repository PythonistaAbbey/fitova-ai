# FITOVA AI: Scientific Validation Protocol

Status: Draft v0.1, for review by an anthropometry or ergonomics lab and an ethics committee before any participant is
recruited. Statistics are implemented in `engine/fitova_engine/validation/stats.py` and unit-tested against
published reference values (Shrout & Fleiss ICC).

## 1. Objectives

1. Estimate agreement between FITOVA measurements and trained manual measurement, and a validated 3D body scanner
   where available, for each registry definition (`MEASUREMENT_DEFINITIONS.md`).
2. Estimate test–retest repeatability of FITOVA scans.
3. Estimate failure rates and subgroup performance.
4. Decide, per definition version × engine version × calibration source, whether acceptance criteria are met. A
   passing decision creates the `ValidationRecord` that enables *production-ready* status.
5. Estimate garment fitting success in a downstream tailoring study.

No accuracy claim may be published or marketed unless it comes from a completed study under this protocol.

## 2. Design

Prospective method-comparison study with repeated measures. Pre-registered analysis plan (OSF or similar) before data
collection. Three phases:

| Phase | n | Purpose | Data use |
|---|---|---|---|
| P0 Engineering | 10–15 | Capture protocol optimisation (duration, distance, lighting, clothing), threshold tuning | Development only, never reported as accuracy |
| P1 Controlled pilot | 30–50 | First agreement estimates, power calculation for P2 | Split by participant: development 60% / calibration 20% / test 20% |
| P2 Independent validation | ≥ 150 (power-based, see §9) | Acceptance decisions | **Test only**: participants never used for development or calibration |

Participants are split **by person**, never by scan. The engine version is frozen (hash recorded) before the test
data is unblinded.

## 3. Participants

Consenting adults (18+), recruited to cover: height (≤ 155, 155–170, 170–185, > 185 cm), BMI categories including
≥ 35, body shapes, Fitzpatrick skin types I–VI (balanced, at least 15% per pair of types), age groups (18–29, 30–44, 45–59, 60+),
sex (**at least 40% women and at least 40% men in every phase**, with error reported separately by sex for every
definition), and in P2, sites in at least two target regions (e.g. Nigeria and Malaysia or GCC). Exclusions: pregnancy (a
separate study), conditions preventing unassisted standing for 60 s, or unwillingness to wear close-fitting clothing.
Participants can choose a **measurer of the same gender**, so the team must include trained women and men
measurers at every site. Headwear (hijab or headscarf) is a recorded capture condition, as is the bra worn (type
only) for bust-based measurements. Ethics approval, written informed consent, the right to withdraw, compensation, and data handling per
`SECURITY_AND_PRIVACY.md`. Scans collected under this protocol may be used for model development **only** where the
participant gave separate, explicit consent for that.

## 4. Capture conditions

Factors varied in a planned matrix: smartphone model (≥ 6 models across iOS and Android, price tiers), lighting
(controlled ≥ 300 lux even; domestic mixed), background (plain vs. domestic), clothing (protocol close-fitting;
typical everyday; one loose garment condition for robustness only), capture method A and B, calibration source
(self-reported height, measured height, ChArUco floor sheet, tape). Each participant gets **at least 2 complete scans
per condition**, with repositioning in between. Customers capture without staff touching the phone (operator
instructions only), to mirror real use.

## 5. Reference measurements

- Two measurers (trained tailors or ISAK-accredited anthropometrists), each measures every definition **twice**,
  blinded to each other and to FITOVA results. Landmarks are palpated and marked per the definition text.
- Instruments: calibrated non-stretch tape (checked against a steel rule each session), stadiometer, anthropometer
  for breadths, standardised seated platform for crotch depth.
- Reference value = mean of the two measurers' means. Intra- and inter-measurer TEM are reported. Reference
  quality thresholds (provisional): relative TEM ≤ 1.5% for girths and ≤ 1% for lengths. A measurement exceeding
  them for a participant triggers a third measurement.
- Where available, a validated 3D body scanner (e.g. a booth scanner meeting ISO 20685-1 methodology) is used as a
  secondary reference.

## 6. Outcomes per definition (and per subgroup)

Mean signed error (bias), SD of error, MAE, median AE, RMSE, 95% limits of agreement with 95% CIs (Bland–Altman, with
the proportional-bias regression), % within garment tolerance, TEM and relative TEM (scan–rescan), repeatability
coefficient, ICC(2,1) absolute agreement and ICC(3,1) consistency, failure rate (no estimate or rescan required), and
the share of each status. **Correlation alone is never used to claim accuracy.**

## 7. Acceptance criteria (per definition × engine version × calibration source)

All must hold on the P2 test set:

1. MAE ≤ provisional target (master brief §21) where defined, otherwise ≤ the garment tolerance below.
2. Both 95% limits of agreement within ± garment tolerance, **or** the LoA 95% CI upper bound within 1.25 × tolerance
   (pre-registered choice).
3. |Bias| ≤ 0.5 × tolerance, with no significant proportional bias above a pre-registered slope.
4. Repeatability coefficient ≤ tolerance.
5. Failure rate ≤ 10%.
6. No subgroup with n ≥ 15 has MAE > 1.5 × target.

Provisional targets: shoulder width 0.5 cm, sleeve 0.7 cm, torso length 1.0 cm, chest, waist and hip 1.5 cm, inseam
1.0 cm. Garment tolerances come from tailor panels per template (to be defined in M5; placeholder ± 1 cm lengths,
± 2 cm girths). Targets below the reference's own TEM are flagged as not demonstrable.

Measurements failing acceptance remain *review required* or *manual*. The limitation is reported transparently.

## 8. Analysis

- Pre-registered primary analysis per definition. Mixed-effects models (participant random effect; phone, lighting,
  calibration source and capture method as fixed effects) for factor effects.
- Holm correction across definitions for hypothesis tests. Agreement statistics are estimates, reported with CIs.
- Outlier handling: no exclusion of errors post hoc. Failed scans count as failures.
- Deliverables: a Jupyter validation notebook (`validation/` in M7) producing the statistical accuracy report from
  raw CSVs, and Bland–Altman plots per definition and subgroup.

## 9. Sample size

The precision of a 95% LoA is approximately ± 1.96 × √(3/n) × SD. For n = 50 that is about ± 0.48 SD, and for
n = 150 about ± 0.28 SD. P2 size is set from P1 SDs, so that the LoA CI half-width is ≤ 0.25 × tolerance for the
priority definitions, with subgroup minimums of n ≥ 15.

## 10. Garment fitting study (M7)

Pilot tailors make garments (≥ 3 templates) from FITOVA-approved measurements for consenting customers. A blinded
fitting assessment uses a standard fit checklist. Outcome: first-fitting success rate (no major alteration), compared
with tape-measured controls.

## 11. Data management

Pseudonymous participant IDs; reference sheets kept separately from scans; raw video retained only for the
consented study duration; analysis datasets contain measurements plus metadata (no images). Data dictionary and
version hashes archived with each report.

## 12. Engineering experiments before P1 (Milestones 2–3)

| Experiment | Question | Measure |
|---|---|---|
| E1 Capture duration | 20 vs 30 vs 40 s rotation | Angular coverage gaps, blur rate, completion rate |
| E2 Distance/height | Camera 2.0–3.5 m, height 0.8–1.2 m | Body fill fraction, landmark visibility |
| E3 ChArUco range | Board detection vs distance/angle, A4 vs A3 | Detection rate, height-from-ground-plane error vs stadiometer |
| E4 Quality thresholds | Tune `THRESHOLDS` | ROC vs expert accept/reject labels |
| E5 Rigid mannequin | Engine error without posture/breathing noise | Error vs tape on mannequin |
