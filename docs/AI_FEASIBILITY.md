# FITOVA AI: Technical Feasibility Assessment

Status: Draft v0.1 (Milestone 1). Licensing details are in `MODEL_LICENSING.md`. Statements marked **[verify]**
must be confirmed against primary sources before commercial reliance.

## 1. Bottom line

- Remote body measurement from a phone video of a clothed person is **feasible for a subset of tailoring
  measurements**: lengths, and limb, hip and waist circumferences. Trunk circumferences at the chest and bust, plus
  through-crotch measurements (rise, armhole), are hard. These need specialised captures or tape confirmation.
- The provisional targets (e.g. **≤1.5 cm MAE** for chest, waist and hip) are **more ambitious than published
  results** of commercial smartphone apps, which typically show 1.3–4.4 cm RMSE and systematic bias on trunk
  girths (§2). They are research goals, not claims.
- **Full-rotation capture is the right protocol.** Published precision for full-rotation phone capture matches
  booth scanners and beats 2-photo apps [2].
- **Scale calibration dominates absolute error.** A self-reported height with σ ≈ 1.5 cm alone introduces ≈0.9%
  scale error, about 0.9 cm on a 100 cm chest. That is most of the 1.5 cm error budget. Independent metric
  calibration (floor ChArUco sheet, native depth, verified tape) is needed for production-ready status.
- **Licensing is the biggest non-technical risk.** The most accurate open human-mesh-recovery stack (SMPL/SMPL-X and
  everything trained on it) is non-commercial by default.

## 2. Evidence from published validation studies

| Study | Setup | Key result |
|---|---|---|
| Tinsley et al. 2024 [2] | 46 adults; 2-photo app vs full-rotation app vs 2 booth scanners; duplicate scans | Mean circumference TEM: 2-photo 0.9 cm; **rotation app 0.5 cm**; booths 0.6–0.8 cm |
| Graybeal et al. 2023 [9] | 115 adults; 2 apps, several phones vs tape | ICC ≥ 0.93; precision error 0.5–1.9 cm; **significant mean bias** (WC under, HC over) |
| McCarthy et al. 2024 [6] | 44 adults, BMI 18.5–48.5 vs trained anthropometrist | WC MAE 3.4 ± 2.6 cm, RMSE 4.4 cm; small but significant Bland–Altman bias |
| Nácher-Fernández et al. 2026 [10] | 264 young adults vs ISAK level-3 anthropometrists | Good repeatability for waist/hip/leg girths, poorer for arm lengths and breadths; **systematic bias**; CCC > 0.8 only for waist, hip, iliospinale height |
| Briguglio et al. 2025 [14] | 53 adults, photogrammetry avatar, 22 regions | Limbs agree well; **chest bias −2.44 cm**, armpit and trunk worst |
| Cheng et al. 2026 [1] | 144 participants, PolyCam photogrammetry vs Fit3D | Bias < 16 mm, ICC > 0.8; mannequin bias < 3.5 mm |
| Choudhary et al. 2023 [11] | 1,200 participants, front/side/back photos, CNN (Amazon Halo) | Accurate WHR; shows the value of very large labelled datasets |
| Lin et al. 2025 [4] | 80 subjects, 3 views, segmentation + PIFuHD + registration | Girth MAE within 2 cm |
| Scataglini et al. 2025 [3] | Systematic review, 13 studies | Strong reliability; calls for standardised protocols and algorithm development |

**Implications for FITOVA:** (a) report bias, not just correlation; (b) expect trunk circumferences to be the
hardest; (c) build repeatability checks in from day one; (d) a large, consented, labelled dataset is a competitive
moat. Purchased or partner datasets need licences that allow commercial use.

Note on the reference: manual tape measurements have their own error. Trained-measurer TEM for waist is often
around 1 cm. An AI-vs-tape MAE can't be meaningfully demonstrated below the reference's own error. The validation
protocol therefore uses two measurers and reports reference TEM alongside AI error.

## 3. Technology evaluation

Scale: ●●● strong, ●● adequate, ● weak.

| Technology | Role | Accuracy contribution | Compute | Licence (summary) | Privacy | Mobile | Decision |
|---|---|---|---|---|---|---|---|
| MediaPipe Pose Landmarker | 33 skeletal landmarks, world coords, person mask | ●● (joint centres, not surface points) | Light; runs in browser via WASM/WebGL | Apache-2.0 [verify model card] | ●●● on-device possible | ●●● | **Adopt** for live assistant + Stage 2 |
| OpenCV | Video I/O, ChArUco, PnP, image metrics | ●●● for geometry | Light | Apache-2.0 | n/a | ●● (opencv.js) | **Adopt** |
| PyTorch | Model inference/training | n/a | GPU for heavy models | BSD-3 | n/a | ● (export to ONNX/TFLite) | **Adopt** for Stage 4+ |
| Person segmentation (MediaPipe masks, SAM 2, BiRefNet) | Silhouettes | ●●● silhouette quality drives Method A | Light → heavy | Apache-2.0 / Apache-2.0 / MIT [verify each] | ●●● | MediaPipe ●●● | **Adopt** MediaPipe now; evaluate SAM 2 for offline refinement |
| SMPL / SMPL-X | Parametric body models | ●●● ecosystem | Moderate | **Non-commercial** (MPI); commercial via Meshcapade | n/a | ● | **Do not ship without commercial licence** |
| HMR family (HMR2.0, CLIFF, PyMAF, etc.) | Single-image mesh recovery | ●● shape is weakly constrained from 1 view | GPU | Code often MIT but **depends on SMPL** + non-commercial datasets | n/a | ● | Research benchmark only |
| Commercially usable body models (Anny, GHUM/GHUML, MakeHuman-derived, in-house PCA from licensed scans) | Method B | ●●–●●● (to evaluate) | Moderate | Candidate permissive licences [verify] | n/a | ● | **Evaluate in M4** |
| Monocular depth (Depth Anything V2-Small, MiDaS) | Auxiliary depth cues | ● for metric body shape (relative depth, cm-level errors) | GPU | Small: Apache-2.0; larger V2: CC-BY-NC; MiDaS MIT | n/a | ● | Auxiliary only; not a scale source |
| Multi-view silhouettes (visual hull / Cauchy slices) | Method A | ●●● for convex girths with good coverage | Light | Own code | n/a | ●● | **Adopt as baseline** |
| Photogrammetry / SfM | Dense reconstruction | ●● on clothed, textureless, rotating subject (assumes static scene) | Heavy | Various (COLMAP BSD) | Requires many frames | ● | Not for self-rotation; revisit for assisted capture |
| Camera calibration (intrinsics from metadata, ChArUco) | Metric geometry | ●●● | Light | Own + OpenCV | n/a | ●● | **Adopt** |
| Apple ARKit (LiDAR depth, body tracking) | Metric depth | ●●● where LiDAR present | On device | Apple developer terms | ●●● | iOS Pro models only | **M9 native** |
| Google ARCore Depth API | Depth from motion / ToF | ●● | On device | Google terms; SDK licence [verify] | ●●● | Supported Android devices | **M9 native** |
| ISO 8559-1/-2/-3, ISO 20685, ISO 7250-1 | Definitions, 3D scan methodology | Defines "correct" | n/a | Copyrighted standards: purchase | n/a | n/a | **Purchase** 8559-1 and 20685-1 before finalising definitions |

## 4. Error budget (circumference, 100 cm torso girth, provisional)

| Source | Estimated 1σ | Mitigation |
|---|---|---|
| Scale: self-reported height | ~0.9 cm | ChArUco floor sheet, verified tape, depth |
| Scale: ChArUco ground plane (synthetic test: <1% height error) | 0.2–0.5 cm (to measure) | Board size, distance, intrinsics quality |
| Clothing thickness / looseness | 0.5–3 cm, biased positive | Close-fitting protocol; clothing offset model trained on consented data; flag loose garments |
| Silhouette segmentation error (±1 px at ~0.15 cm/px) | ~0.3–0.6 cm | Higher-res frames, refinement models |
| Yaw estimate error | small for near-elliptical sections | Silhouette-width-based yaw refinement |
| Level (height) misplacement | 0.5–2 cm where girth changes fast (waist/hip slope) | Landmark-anchored levels; definition-specific search windows |
| Posture, breathing, sway between views | 0.5–1 cm | Temporal consistency; reject large sway |
| Arms overlapping torso in side views | large at chest | Arm-abduction check; exclude contaminated angles; bent-arm capture |

The budget explains why chest and bust are tier-1 *candidates* but most likely to stay *review required*.

## 5. Recommended engine (selected for Milestones 2–4)

1. On-device MediaPipe for live guidance (no video leaves the device until the customer submits).
2. Server: Stage 1–3 as implemented; Stage 4 Method A (Cauchy slices) first, because it is licence-free and testable,
   and Method B with a commercially licensed body model, chosen after the M4 evaluation.
3. Calibration: floor ChArUco sheet + height; native depth in M9.
4. All statuses gated by the validation study.

## References

[1] [Validation of Smartphone-Based Photogrammetric 3D Body Scanning for Automated Anthropometric Measurements Compared with a Commercial Depth-Sensor-Based Body Scanner](https://consensus.app/papers/details/w:b5a074ef-ab8e-4645-86d1-a854f8eafa0f/?utm_source=claude_desktop) (Cheng et al., 2026, Sensors)
[2] [Mobile phone applications for 3-dimensional scanning and digital anthropometry: a precision comparison with traditional scanners](https://consensus.app/papers/details/w:86ba8b9e-7988-471b-a84d-068ddaf59a33/?utm_source=claude_desktop) (Tinsley et al., 2024, Eur J Clin Nutr)
[3] [Smartphone and tablet-based 3D scanner for anthropometric assessments in adults: a systematic review](https://consensus.app/papers/details/w:5b650ef2-56d5-4f4b-af65-906ca736735c/?utm_source=claude_desktop) (Scataglini et al., 2025, BioMed Eng OnLine)
[4] [Low-cost 3D human body reconstruction under limited views and girth measurement for the apparel customisation](https://consensus.app/papers/details/w:eb4f20ba-93b1-420a-ad44-6eaea0e806c7/?utm_source=claude_desktop) (Lin et al., 2025, Ergonomics)
[6] [Beyond Body Mass Index: Accurate Metabolic Disease-Risk Phenotyping With 3D Smartphone Application](https://consensus.app/papers/details/w:b7ada504-29c5-4e50-a1b8-b83c4f5d092a/?utm_source=claude_desktop) (McCarthy et al., 2024, Obesity Sci Pract)
[9] [Evaluation of automated anthropometrics produced by smartphone-based machine learning](https://consensus.app/papers/details/w:ed70a6ac-689c-4bb7-a9ba-d2f1b5ebc44b/?utm_source=claude_desktop) (Graybeal et al., 2023, Br J Nutr)
[10] [Agreement and repeatability between manual anthropometry and mobile 3D digital anthropometry in young adults](https://consensus.app/papers/details/w:1e71dbf5-51a5-415b-8c1d-14c8800623d6/?utm_source=claude_desktop) (Nácher-Fernández et al., 2026, JISSN)
[11] [Development and validation of an accurate smartphone application for measuring waist-to-hip circumference ratio](https://consensus.app/papers/details/w:b14ad39e-c4e2-4fa5-8127-5e87e99efd0b/?utm_source=claude_desktop) (Choudhary et al., 2023, npj Digit Med)
[14] [Anthropometric Measurements from a 3D Photogrammetry-Based Digital Avatar](https://consensus.app/papers/details/w:f65af3c9-fbdc-4767-ac94-1d4c0e10067a/?utm_source=claude_desktop) (Briguglio et al., 2025, Appl Sci)

Literature search via Consensus. Upgrade to Consensus Pro to include more data like study design and key takeaways for every result.: https://consensus.app/pricing/?utm_source=claude_desktop
