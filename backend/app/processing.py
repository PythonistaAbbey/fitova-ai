"""Scan processing orchestration.

Implemented: Stage 1 (decode, frame sampling, redundancy removal, image quality),
Stage 2 pose + segmentation when FITOVA_ENABLE_POSE=1 (MediaPipe), capture-level
quality checks. Stages 4-6 (reconstruction, mesh measurement) are not implemented,
so no body measurements are produced: the API says so explicitly instead of
returning placeholders.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np

from fitova_engine import ENGINE_VERSION
from fitova_engine.pipeline.pose import orientation_bin, yaw_degrees
from fitova_engine.pipeline.video import annotate_metrics, drop_redundant, probe, sample_frames
from fitova_engine.quality import assess_capture, assess_frame, manual_required_measurements
import cv2

from fitova_engine.quality.assess import THRESHOLDS, sustained_drift
from fitova_engine.quality.metrics import global_shift, lower_silhouette, register_background

STAGES = {
    "1_preprocessing": "implemented",
    "2_pose": "implemented (optional, MediaPipe)",
    "3_segmentation": "implemented via MediaPipe pose masks (optional)",
    "4_reconstruction": "not implemented",
    "5_mesh_processing": "geometry primitives implemented; no mesh source yet",
    "6_measurement_extraction": "not implemented end-to-end",
}


def run_quality(video_path: Path, has_calibration: bool, self_rotation: bool, enable_pose: bool) -> dict:
    info = probe(str(video_path))
    frames = drop_redundant(list(sample_frames(str(video_path), target_fps=4.0)))
    annotate_metrics(frames)

    detector = None
    if enable_pose:
        from fitova_engine.pipeline.pose import MediaPipePoseDetector

        detector = MediaPipePoseDetector("full")

    frame_reports, bins, heights, shifts, drifts = [], [], [], [], []
    lower_knee, lower_shin, tracking_lost = [], [], []
    ref_img = ref_bg = None
    kernel = np.ones((25, 25), np.uint8)
    try:
        prev = None
        for f in frames:
            if detector is not None:
                poses = detector.detect(f.image)
            else:
                poses = None
            if poses is not None:
                frontal = True
                if poses.people:
                    y = yaw_degrees(poses.people[0])
                    if y is not None:
                        f.orientation = orientation_bin(y)
                        bins.append(f.orientation)
                        frontal = f.orientation in ("front", "back")
                    m = poses.people[0].mask
                    if m is not None and (m > 0.5).any():
                        rows = np.where((m > 0.5).any(axis=1))[0]
                        heights.append(float(rows[-1] - rows[0]))
                else:
                    m = None
                tracking_lost.append(len(poses.people) != 1)
                if len(poses.people) == 1 and f.orientation in ("front", "back") and m is not None:
                    for level, out in ((THRESHOLDS["knee_level"], lower_knee), (THRESHOLDS["shin_level"], lower_shin)):
                        ls = lower_silhouette(m, level=level)
                        if ls is not None:
                            out.append(ls.single_wide_run)
                frame_reports.append(assess_frame(f.metrics, poses, frontal=frontal))
            bg = None
            if poses is not None and poses.people and poses.people[0].mask is not None:
                person = cv2.dilate((poses.people[0].mask > 0.2).astype(np.uint8), kernel)
                bg = person == 0
            if prev is not None:
                dx, dy = global_shift(prev, f.image, bg)
                shifts.append(float(np.hypot(dx, dy)))
            if ref_img is None:
                ref_img, ref_bg = f.image, bg
            else:
                reg = register_background(ref_img, ref_bg, f.image, bg)
                drifts.append(None if reg is None else reg.displacement_px(f.image.shape[0]) / f.image.shape[0])
            prev = f.image
    finally:
        if detector is not None:
            detector.close()

    if detector is None:
        # Without pose we cannot assess framing/views: say so and fail closed.
        cap = assess_capture([], [], shifts, [], has_calibration, self_rotation)
        cap.issues = [i for i in cap.issues if i.code.value != "insufficient_views"]
        from fitova_engine.quality.assess import IssueCode, Severity

        cap.add(IssueCode.NOT_ASSESSED, Severity.BLOCKING, "pose detection disabled: framing and view coverage unchecked")
    else:
        cap = assess_capture(frame_reports, bins, shifts, heights, has_calibration, self_rotation,
                             camera_drift_frac=drifts, lower_merged_knee=lower_knee, lower_merged_shin=lower_shin,
                             tracking_lost=tracking_lost)

    issues = [{"code": i.code.value, "severity": i.severity.value, "detail": i.detail, "guidance": i.guidance}
              for i in cap.issues]
    per_frame_blocking = sum(1 for r in frame_reports if r.blocking)
    stats = {
        "engine_version": ENGINE_VERSION,
        "duration_s": round(info.duration_s, 2),
        "resolution": [info.width, info.height],
        "frames_sampled": len(frames),
        "frames_with_blocking_issues": per_frame_blocking,
        "orientation_bins": sorted(set(bins)),
        "max_camera_shift_px": max(shifts) if shifts else None,
        "max_camera_drift_pct": round(100 * max(d for d in drifts if d is not None), 2)
        if any(d is not None for d in drifts) else None,
        "sustained_camera_drift_pct": round(100 * sustained_drift([d for d in drifts if d is not None]), 2)
        if any(d is not None for d in drifts) else None,
        "body_height_spread_pct": round(float(100 * (np.percentile(heights, 95) - np.percentile(heights, 5))
                                              / np.median(heights)), 1)
        if len(heights) >= 2 else None,
        "tracking_loss_pct": round(100 * sum(tracking_lost) / len(tracking_lost), 1) if tracking_lost else None,
        "legs_merged_at_knee_pct": round(100 * sum(lower_knee) / len(lower_knee), 1) if lower_knee else None,
        "legs_merged_at_shin_pct": round(100 * sum(lower_shin) / len(lower_shin), 1) if lower_shin else None,
        "manual_required_measurements": sorted(manual_required_measurements(cap)),
        "median_sharpness": float(np.median([f.metrics.sharpness for f in frames])) if frames else None,
        "stages": STAGES,
    }
    return {"status": cap.status, "issues": issues, "stats": stats, "thresholds_version": cap.thresholds_version}
