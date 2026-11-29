import { describe, expect, it } from "vitest";
import {
  LM, ReadyGate, RotationCoverage, assessLive, cmToFeetInches, feetInchesToCm, orientationBin, topIssue, yawDegrees,
  type Pt,
} from "@/lib/guidance";

/** Synthetic frontal pose (test fixture, mirrors engine/tests/conftest.py). */
function pose({ abduction = 0.08, top = 0.1, bottom = 0.9, vis = 0.99, cx = 0.5 } = {}): Pt[] {
  const h = bottom - top;
  const p: Pt[] = Array.from({ length: 33 }, () => ({ x: cx, y: top + 0.06 * h, visibility: vis }));
  const put = (i: number, x: number, y: number) => (p[i] = { x, y, visibility: vis });
  const sy = top + 0.18 * h, hy = top + 0.52 * h, ky = top + 0.75 * h, ay = top + 0.96 * h;
  for (const [s, e, hip, k, a, heel, foot, sg] of [
    [LM.leftShoulder, LM.leftElbow, LM.leftHip, LM.leftKnee, LM.leftAnkle, LM.leftHeel, LM.leftFoot, 1],
    [LM.rightShoulder, LM.rightElbow, LM.rightHip, LM.rightKnee, LM.rightAnkle, LM.rightHeel, LM.rightFoot, -1],
  ]) {
    put(s, cx + sg * 0.08, sy);
    put(e, cx + sg * (0.08 + abduction), sy + 0.17 * h);
    put(hip, cx + sg * 0.05, hy);
    put(k, cx + sg * 0.05, ky);
    put(a, cx + sg * 0.05, ay);
    put(heel, cx + sg * 0.05, bottom - 0.005);
    put(foot, cx + sg * 0.06, bottom);
  }
  return p;
}

const codes = (people: Pt[][], extra: Partial<Parameters<typeof assessLive>[0]> = {}) =>
  assessLive({ people, aspect: 9 / 16, luma: 128, frontal: true, ...extra }).map((i) => i.code);

describe("assessLive", () => {
  it("passes a well-framed pose", () => expect(codes([pose()])).toEqual([]));
  it("flags framing problems", () => {
    expect(codes([pose({ bottom: 1.0 })])).toContain("feet_out_of_frame");
    expect(codes([pose({ top: 0 })])).toContain("head_out_of_frame");
    expect(codes([pose({ top: 0.35, bottom: 0.7 })])).toContain("too_far");
  });
  it("flags people, arms, occlusion and light", () => {
    expect(codes([])).toEqual(["no_person"]);
    expect(codes([pose(), pose({ cx: 0.2 })])).toContain("multiple_people");
    expect(codes([pose({ abduction: 0 })])).toContain("arms_too_close");
    const t = pose();
    t[LM.leftElbow] = { x: t[LM.leftShoulder].x + 0.2, y: t[LM.leftShoulder].y, visibility: 1 };
    expect(codes([t])).toContain("arms_too_high");
    expect(codes([pose({ vis: 0.1 })])).toContain("occluded_landmarks");
    expect(codes([pose()], { luma: 30 })).toContain("low_light");
  });
  it("skips frontal-only checks in side views", () => {
    expect(codes([pose({ abduction: 0 })], { frontal: false })).not.toContain("arms_too_close");
  });
  it("prioritises the most important instruction", () => {
    const issues = assessLive({ people: [pose({ abduction: 0, bottom: 1 })], aspect: 0.56, luma: 30, frontal: true });
    expect(topIssue(issues)?.code).toBe("low_light");
  });
});

function world(yaw: number): Pt[] {
  const w: Pt[] = Array.from({ length: 33 }, () => ({ x: 0, y: 0, z: 0 }));
  const t = (yaw * Math.PI) / 180;
  const r = { x: -Math.cos(t) * 0.18, z: Math.sin(t) * 0.18 };
  w[LM.rightShoulder] = { x: r.x, y: -0.5, z: r.z };
  w[LM.leftShoulder] = { x: -r.x, y: -0.5, z: -r.z };
  w[LM.rightHip] = { x: r.x, y: 0, z: r.z };
  w[LM.leftHip] = { x: -r.x, y: 0, z: -r.z };
  return w;
}

describe("orientation", () => {
  it.each([[0, "front"], [180, "back"], [90, "side_left"], [-90, "side_right"], [45, "diagonal_front_left"]])(
    "yaw %d -> %s (same convention as engine)", (yaw, bin) => {
      const y = yawDegrees(world(yaw as number));
      expect(Math.abs(((y - (yaw as number) + 540) % 360) - 180)).toBeLessThan(1e-6);
      expect(orientationBin(y)).toBe(bin);
    });

  it("tracks rotation coverage", () => {
    const c = new RotationCoverage(2);
    for (const yaw of [0, 0, 45, 45, 90, 90, 135, 135, 180, 180]) c.add(orientationBin(yaw));
    expect(c.complete()).toBe(false);
    for (const yaw of [-135, -135, -90, -90]) c.add(orientationBin(yaw));
    expect(c.complete()).toBe(true);
    expect(c.progress()).toBeCloseTo(7 / 8);
  });
});

describe("helpers", () => {
  it("ready gate needs a continuous pass", () => {
    const g = new ReadyGate(1000);
    expect(g.update(0, true)).toBe(false);
    expect(g.update(600, false)).toBe(false);
    expect(g.update(700, true)).toBe(false);
    expect(g.update(1700, true)).toBe(true);
  });
  it("converts units", () => {
    expect(cmToFeetInches(177.8)).toEqual({ ft: 5, inch: 10 });
    expect(feetInchesToCm(5, 10)).toBeCloseTo(177.8, 1);
  });
});
