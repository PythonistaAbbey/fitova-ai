// Downloads the MediaPipe Pose Landmarker (lite, Apache-2.0 per model card) into public/models.
import { mkdirSync, writeFileSync, existsSync } from "node:fs";
const url = "https://storage.googleapis.com/mediapipe-models/pose_landmarker/pose_landmarker_lite/float16/latest/pose_landmarker_lite.task";
const out = "public/models/pose_landmarker_lite.task";
if (!existsSync(out)) {
  mkdirSync("public/models", { recursive: true });
  const res = await fetch(url);
  if (!res.ok) throw new Error(`download failed: ${res.status}`);
  writeFileSync(out, Buffer.from(await res.arrayBuffer()));
  console.log("saved", out);
}
