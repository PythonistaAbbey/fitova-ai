// Self-host MediaPipe WASM so the capture page does not depend on a third-party CDN.
// The pose model (.task) is fetched by scripts/fetch-pose-model.mjs (not committed: large binary).
import { cpSync, existsSync, mkdirSync } from "node:fs";
const src = "node_modules/@mediapipe/tasks-vision/wasm";
const dst = "public/mediapipe/wasm";
if (existsSync(src)) {
  mkdirSync(dst, { recursive: true });
  cpSync(src, dst, { recursive: true });
  console.log("copied MediaPipe wasm to", dst);
}
