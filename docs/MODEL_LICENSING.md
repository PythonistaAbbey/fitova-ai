# FITOVA AI: Model, Library, Dataset and Asset Licensing Review

Status: Draft v0.1. **This is an engineering review, not legal advice.** Every item marked **[verify]** must be
confirmed against the licence text at the source, and the final list must be reviewed by counsel before commercial
launch. Licences change: record the version and date checked for each dependency in the SBOM.

## ⚠️ Key flags

1. **SMPL, SMPL-X, SMPL+H, MANO, FLAME (Max Planck Institute for Intelligent Systems)** are licensed for
   **non-commercial scientific research only**. Commercial use needs a separate licence, offered through
   **Meshcapade**. Anything that requires these model files inherits the restriction. That includes SMPLify-X,
   VIBE, PARE, PyMAF, CLIFF, HMR 2.0/4DHumans, TokenHMR and similar, even when their *code* is MIT or Apache.
   **FITOVA must not ship SMPL-family models or SMPL-derived weights without a commercial licence.**
2. **Training datasets** behind most human-mesh models (AGORA, BEDLAM, 3DPW, Human3.6M, MPI-INF-3DHP, etc.) are
   non-commercial or academic-only. Weights trained on them may not be usable commercially even if the model code is
   permissive. **[verify per dataset]**
3. **ISO standards** (8559-1/-2/-3, 20685, 7250-1) are copyrighted. We paraphrase definitions and must buy the
   standards to verify them. We never reproduce the standard text.
4. **AGPL/GPL components** (e.g. Ultralytics YOLO: AGPL-3.0; Robust Video Matting: GPL-3.0; MakeHuman *application
   code*: AGPL-3.0; FFmpeg built with `--enable-gpl`) would impose copyleft on a networked service or a distributed
   app. Avoid them, or isolate them only after legal review.
5. **Mixed-licence model families:** Depth Anything V2 Small is Apache-2.0, while Base/Large are **CC-BY-NC-4.0**.
   Meta Sapiens is **CC-BY-NC-4.0**. Check the exact checkpoint, not just the repository.

## Status legend

✅ usable commercially (licence obligations noted) · ⚠️ restricted or needs a commercial agreement · ❌ do not use in product · 🔍 to verify

## Libraries in use or planned

| Component | Licence | Status | Notes |
|---|---|---|---|
| MediaPipe (framework, Tasks API) | Apache-2.0 | ✅ | NOTICE attribution |
| MediaPipe Pose Landmarker models (lite/full/heavy) | Apache-2.0 per model card **[verify]** | ✅🔍 | Downloaded at runtime from Google storage; pin hashes |
| OpenCV (≥ 4.5, incl. ArUco/ChArUco) | Apache-2.0 | ✅ | pip wheels bundle an LGPL FFmpeg build (see FFmpeg) |
| NumPy, SciPy, shapely | BSD-3-Clause | ✅ | |
| trimesh | MIT | ✅ | |
| mapbox-earcut (triangulation, dev/test) | ISC **[verify]** | ✅🔍 | Only needed for mesh extrusion in tests |
| Open3D | MIT | ✅ | Planned M4 |
| PyTorch | BSD-3-Clause | ✅ | |
| FFmpeg | LGPL-2.1+ (default build); GPL if `--enable-gpl` | ✅ with LGPL build | Dynamic linking; no x264/GPL codecs in product images |
| FastAPI, Pydantic, SQLAlchemy, Starlette | MIT | ✅ | |
| PostgreSQL | PostgreSQL Licence | ✅ | |
| Redis | RSALv2/SSPLv1 for 7.4+; AGPLv3 option from 8.0 **[verify]** | ⚠️🔍 | Self-hosting as an internal queue is generally fine; managed offerings or Valkey (BSD-3) are alternatives |
| Next.js, React, Three.js, React Three Fiber, Tailwind CSS, shadcn/ui | MIT | ✅ | |
| Sora, Manrope fonts | SIL Open Font License 1.1 | ✅ | Self-host; include OFL text |

## Pose, segmentation and depth candidates

| Model | Licence (code / weights) | Status |
|---|---|---|
| MediaPipe Pose / Image Segmenter | Apache-2.0 / Apache-2.0 **[verify model cards]** | ✅🔍 |
| RTMPose / MMPose | Apache-2.0 / trained on COCO etc. **[verify dataset terms]** | 🔍 |
| ViTPose | Apache-2.0 / dataset-dependent | 🔍 |
| OpenPose | Academic licence; commercial fee | ⚠️ |
| Ultralytics YOLO-pose | AGPL-3.0 or Ultralytics Enterprise licence | ❌ (unless licensed) |
| Segment Anything (SAM) and SAM 2 | Apache-2.0 | ✅ |
| SAM 3 and later | Custom Meta licence **[verify]** | 🔍 |
| BiRefNet | MIT **[verify]** | ✅🔍 |
| U²-Net | Apache-2.0 | ✅ |
| Robust Video Matting | GPL-3.0 | ❌ |
| Meta Sapiens | CC-BY-NC-4.0 | ❌ |
| Depth Anything V2 Small / Base-Large | Apache-2.0 / CC-BY-NC-4.0 | ✅ Small only |
| MiDaS | MIT | ✅ |
| Apple Depth Pro | Apple custom licence **[verify]** | 🔍 |

## Parametric body models and mesh recovery

| Model | Licence | Status | Notes |
|---|---|---|---|
| SMPL / SMPL-X / SMPL+H / STAR / SUPR | MPI non-commercial research licences | ⚠️ | Commercial via Meshcapade: request a quote in M4 |
| HMR-family codebases | Code MIT/Apache, but require SMPL + non-commercial data | ⚠️ | Benchmarks only |
| Anny (NAVER LABS Europe, 2025) | Reported permissive (Apache-2.0) **[verify]** | 🔍 | Strong candidate for Method B; check asset provenance |
| GHUM / GHUML (Google Research) | Reported permissive **[verify]** | 🔍 | Candidate |
| MakeHuman assets | CC0 (assets, v1.1+) **[verify]**; app code AGPL-3.0 | 🔍 | Use exported assets only, never link the AGPL code |
| In-house model from licensed scans | Depends on scan licence | Option | E.g. a commercially licensed anthropometric survey (CAESAR via SAE, SizeUSA, national sizing surveys): terms per purchase |

## Datasets

| Dataset | Typical terms | Status |
|---|---|---|
| COCO (annotations CC-BY-4.0; images Flickr, mixed) | Mixed | 🔍 |
| AGORA, BEDLAM, 3DPW, Human3.6M, MPI-INF-3DHP | Non-commercial / academic | ❌ for commercial training |
| CAESAR, SizeUSA, national sizing surveys | Commercial purchase, terms per agreement | ⚠️ negotiate |
| FITOVA consented scans | Our consent terms | ✅ only with separate training opt-in |

## Platform SDKs

Apple ARKit is covered by the Apple Developer Program agreement. Google ARCore SDK is covered by its SDK licence and
the Google APIs Terms **[verify]**. Both are fine for app use. Depth data stays subject to our privacy policy.

## Process

1. Every new dependency needs an SBOM entry with licence, version, date checked, and source URL. CI will fail on
   unknown licences (M8: `pip-licenses` + `license-checker`).
2. Model weights are pinned by hash. The licence of the **weights** and their **training data** are recorded
   separately from the code.
3. Pre-launch legal review of this file.
