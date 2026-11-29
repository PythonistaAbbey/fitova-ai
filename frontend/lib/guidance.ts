/**
 * Live capture guidance: pure functions over pose landmarks and simple image statistics.
 *
 * Mirrors engine/fitova_engine/quality/assess.py (same issue codes, same provisional
 * thresholds) so the on-device assistant and the server quality gate agree. The server
 * remains the authority: passing these checks on the phone does not accept a scan.
 */

export type Pt = { x: number; y: number; z?: number; visibility?: number };

export const LM = {
  nose: 0, leftShoulder: 11, rightShoulder: 12, leftElbow: 13, rightElbow: 14,
  leftHip: 23, rightHip: 24, leftKnee: 25, rightKnee: 26, leftAnkle: 27, rightAnkle: 28,
  leftHeel: 29, rightHeel: 30, leftFoot: 31, rightFoot: 32,
} as const;

export const THRESHOLDS = {
  version: "q-0.2.0-provisional",
  minMeanLuma: 70,
  maxMeanLuma: 210,
  minVisibility: 0.5,
  frameMargin: 0.02,
  minBodyFraction: 0.55,
  maxBodyFraction: 0.95,
  minArmAbductionDeg: 12,
  maxArmAbductionDeg: 60,
};

export type IssueCode =
  | "no_person" | "multiple_people" | "head_out_of_frame" | "feet_out_of_frame" | "too_close" | "too_far"
  | "low_light" | "overexposed" | "occluded_landmarks" | "arms_too_close" | "arms_too_high" | "hold_still";

export type Issue = { code: IssueCode; blocking: boolean };

export const MESSAGES: Record<IssueCode, string> = {
  no_person: "Step into the frame so your whole body is visible.",
  multiple_people: "Only one person should be in the frame.",
  head_out_of_frame: "Raise the camera slightly or step back: your head is outside the frame.",
  feet_out_of_frame: "Your feet are outside the frame. Please move slightly backward.",
  too_close: "Please move slightly backward.",
  too_far: "Please move a little closer to the camera.",
  low_light: "Lighting is insufficient. Turn on more lights or face a window.",
  overexposed: "The image is too bright. Avoid strong light behind or directly on you.",
  occluded_landmarks: "Part of your body is hidden. Make sure nothing blocks the camera.",
  arms_too_close: "Move your arms slightly away from your body.",
  arms_too_high: "Lower your arms: hold them slightly away from your sides, not straight out.",
  hold_still: "Please remain stationary.",
};

/** Priority order: the single most important instruction is shown/spoken first. */
const PRIORITY: IssueCode[] = [
  "low_light", "overexposed", "no_person", "multiple_people", "feet_out_of_frame", "head_out_of_frame",
  "too_close", "too_far", "occluded_landmarks", "arms_too_close", "arms_too_high", "hold_still",
];

export function topIssue(issues: Issue[]): Issue | null {
  for (const code of PRIORITY) {
    const hit = issues.find((i) => i.code === code);
    if (hit) return hit;
  }
  return null;
}

function angleDeg(ax: number, ay: number, bx: number, by: number): number {
  const c = (ax * bx + ay * by) / (Math.hypot(ax, ay) * Math.hypot(bx, by) + 1e-12);
  return (Math.acos(Math.max(-1, Math.min(1, c))) * 180) / Math.PI;
}

/** Vertical body extent in normalised image coords. Head top is extrapolated above the nose. */
export function bodyExtent(lm: Pt[]): { top: number; bottom: number } {
  const ys = lm.map((p) => p.y);
  const shoulderY = (lm[LM.leftShoulder].y + lm[LM.rightShoulder].y) / 2;
  const top = Math.min(...ys) - 0.5 * Math.abs(lm[LM.nose].y - shoulderY);
  return { top, bottom: Math.max(...ys) };
}

export function meanLuma(rgba: Uint8ClampedArray): number {
  let s = 0;
  const n = rgba.length / 4;
  for (let i = 0; i < rgba.length; i += 4) s += 0.299 * rgba[i] + 0.587 * rgba[i + 1] + 0.114 * rgba[i + 2];
  return n ? s / n : 0;
}

export type FrameInput = {
  people: Pt[][]; // normalised landmarks per detected person
  aspect: number; // video width / height
  luma: number | null;
  frontal: boolean; // body roughly facing or backing the camera
};

export function assessLive(f: FrameInput): Issue[] {
  const T = THRESHOLDS;
  const out: Issue[] = [];
  if (f.luma !== null) {
    if (f.luma < T.minMeanLuma) out.push({ code: "low_light", blocking: true });
    if (f.luma > T.maxMeanLuma) out.push({ code: "overexposed", blocking: true });
  }
  if (f.people.length === 0) {
    out.push({ code: "no_person", blocking: true });
    return out;
  }
  if (f.people.length > 1) out.push({ code: "multiple_people", blocking: true });
  const lm = f.people[0];
  const { top, bottom } = bodyExtent(lm);
  if (top < T.frameMargin) out.push({ code: "head_out_of_frame", blocking: true });
  if (bottom > 1 - T.frameMargin) out.push({ code: "feet_out_of_frame", blocking: true });
  if (top >= T.frameMargin && bottom <= 1 - T.frameMargin) {
    const frac = bottom - top;
    if (frac > T.maxBodyFraction) out.push({ code: "too_close", blocking: false });
    else if (frac < T.minBodyFraction) out.push({ code: "too_far", blocking: false });
  }
  if (f.frontal) {
    const essential = [LM.leftShoulder, LM.rightShoulder, LM.leftHip, LM.rightHip, LM.leftKnee, LM.rightKnee,
      LM.leftAnkle, LM.rightAnkle];
    if (essential.some((i) => (lm[i].visibility ?? 1) < T.minVisibility)) {
      out.push({ code: "occluded_landmarks", blocking: true });
    }
    const sides: [number, number, number][] = [
      [LM.leftShoulder, LM.leftElbow, LM.leftHip],
      [LM.rightShoulder, LM.rightElbow, LM.rightHip],
    ];
    for (const [s, e, h] of sides) {
      const a = angleDeg((lm[e].x - lm[s].x) * f.aspect, lm[e].y - lm[s].y, (lm[h].x - lm[s].x) * f.aspect, lm[h].y - lm[s].y);
      if (a < T.minArmAbductionDeg) {
        out.push({ code: "arms_too_close", blocking: false });
        break;
      }
      if (a > T.maxArmAbductionDeg) {
        out.push({ code: "arms_too_high", blocking: false });
        break;
      }
    }
  }
  return out;
}

/** Body yaw from world landmarks, degrees in (-180, 180]; 0 = facing camera. Same convention as the engine. */
export function yawDegrees(world: Pt[]): number {
  const v = [
    world[LM.rightShoulder].x - world[LM.leftShoulder].x + world[LM.rightHip].x - world[LM.leftHip].x,
    (world[LM.rightShoulder].z ?? 0) - (world[LM.leftShoulder].z ?? 0) + (world[LM.rightHip].z ?? 0) - (world[LM.leftHip].z ?? 0),
  ];
  const ang = (Math.atan2(v[1], -v[0]) * 180) / Math.PI;
  return ((((ang + 180) % 360) + 360) % 360) - 180;
}

export type Bin = "front" | "back" | "side_left" | "side_right" | "diagonal_front_left" | "diagonal_front_right"
  | "diagonal_back_left" | "diagonal_back_right";

export function orientationBin(yaw: number): Bin {
  const a = Math.abs(yaw);
  if (a <= 22.5) return "front";
  if (a >= 157.5) return "back";
  const side = yaw > 0 ? "left" : "right";
  if (a >= 67.5 && a <= 112.5) return `side_${side}` as Bin;
  return `diagonal_${a < 90 ? "front" : "back"}_${side}` as Bin;
}

export const ALL_BINS: Bin[] = ["front", "diagonal_front_left", "side_left", "diagonal_back_left", "back",
  "diagonal_back_right", "side_right", "diagonal_front_right"];
export const REQUIRED_BINS: Bin[] = ["front", "side_left", "back", "side_right"];

/** Tracks which viewing angles have been seen with enough good frames during a rotation. */
export class RotationCoverage {
  private counts = new Map<Bin, number>();
  constructor(private readonly minFramesPerBin = 3) {}

  add(bin: Bin): void {
    this.counts.set(bin, (this.counts.get(bin) ?? 0) + 1);
  }

  covered(bin: Bin): boolean {
    return (this.counts.get(bin) ?? 0) >= this.minFramesPerBin;
  }

  coveredBins(): Bin[] {
    return ALL_BINS.filter((b) => this.covered(b));
  }

  complete(): boolean {
    return REQUIRED_BINS.every((b) => this.covered(b)) && this.coveredBins().length >= 6;
  }

  /** Fraction of the 8 angular sectors covered: drives the progress ring. */
  progress(): number {
    return this.coveredBins().length / ALL_BINS.length;
  }
}

/** Requires the frame to pass continuously for `holdMs` before capture starts. */
export class ReadyGate {
  private since: number | null = null;
  constructor(private readonly holdMs = 1500) {}

  update(nowMs: number, ok: boolean): boolean {
    if (!ok) {
      this.since = null;
      return false;
    }
    if (this.since === null) this.since = nowMs;
    return nowMs - this.since >= this.holdMs;
  }

  progress(nowMs: number): number {
    return this.since === null ? 0 : Math.min(1, (nowMs - this.since) / this.holdMs);
  }
}

export function cmToFeetInches(cm: number): { ft: number; inch: number } {
  const total = cm / 2.54;
  let ft = Math.floor(total / 12);
  let inch = Math.round((total - ft * 12) * 10) / 10;
  if (inch >= 12) {
    ft += 1;
    inch -= 12;
  }
  return { ft, inch };
}

export function feetInchesToCm(ft: number, inch: number): number {
  return Math.round((ft * 12 + inch) * 2.54 * 10) / 10;
}
