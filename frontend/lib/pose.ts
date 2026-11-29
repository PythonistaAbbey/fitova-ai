"use client";
/** Loads MediaPipe Pose Landmarker in the browser. Video frames never leave the device here. */
import type { PoseLandmarker } from "@mediapipe/tasks-vision";

const LOCAL_MODEL = "/models/pose_landmarker_lite.task";
const REMOTE_MODEL =
  "https://storage.googleapis.com/mediapipe-models/pose_landmarker/pose_landmarker_lite/float16/latest/pose_landmarker_lite.task";

let cached: Promise<PoseLandmarker> | null = null;

async function modelPath(): Promise<string> {
  try {
    const r = await fetch(LOCAL_MODEL, { method: "HEAD" });
    if (r.ok) return LOCAL_MODEL;
  } catch {}
  return REMOTE_MODEL; // model weights only; no user data is sent
}

export function loadPoseLandmarker(): Promise<PoseLandmarker> {
  if (!cached) {
    cached = (async () => {
      const { FilesetResolver, PoseLandmarker } = await import("@mediapipe/tasks-vision");
      const files = await FilesetResolver.forVisionTasks("/mediapipe/wasm");
      const path = await modelPath();
      const opts = (delegate: "GPU" | "CPU") => ({
        baseOptions: { modelAssetPath: path, delegate },
        runningMode: "VIDEO" as const,
        numPoses: 2, // 2 so we can detect a second person in frame
      });
      try {
        return await PoseLandmarker.createFromOptions(files, opts("GPU"));
      } catch {
        return await PoseLandmarker.createFromOptions(files, opts("CPU"));
      }
    })();
    cached.catch(() => (cached = null));
  }
  return cached;
}
