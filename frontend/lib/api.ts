/** Minimal typed client for the FITOVA API (backend/app/api/scans.py). */

export const API_URL = process.env.NEXT_PUBLIC_FITOVA_API_URL ?? "http://localhost:8000";
// DEVELOPMENT ONLY: the backend accepts "dev:<user_id>" tokens only when FITOVA_ENV=development.
const DEV_USER = process.env.NEXT_PUBLIC_FITOVA_DEV_USER ?? "demo-customer";

export type QualityIssue = { code: string; severity: "blocking" | "warning"; detail: string; guidance: string };
export type QualityReport = {
  status: "pass" | "pass_with_warnings" | "fail";
  issues: QualityIssue[];
  stats: Record<string, unknown>;
  thresholds_version: string;
};
export type MeasurementsResponse = { scan_id: string; measurements: unknown[]; note: string | null };
export type UpperBodyProfile = "chest" | "bust" | "both";
export type Consent = { consent_version: string; purposes: string[]; summary: string[]; raw_video_retention_hours: number };

export class ApiError extends Error {
  constructor(public status: number, message: string) {
    super(message);
  }
}

async function call<T>(path: string, init: RequestInit = {}): Promise<T> {
  const res = await fetch(`${API_URL}${path}`, {
    ...init,
    headers: { Authorization: `Bearer dev:${DEV_USER}`, ...(init.headers ?? {}) },
  });
  if (!res.ok) {
    let msg = res.statusText;
    try {
      const body = await res.json();
      msg = typeof body.detail === "string" ? body.detail : JSON.stringify(body.detail);
    } catch {}
    throw new ApiError(res.status, msg);
  }
  return res.status === 204 ? (undefined as T) : res.json();
}

const json = (body: unknown, extra: Record<string, string> = {}): RequestInit => ({
  method: "POST",
  headers: { "Content-Type": "application/json", ...extra },
  body: JSON.stringify(body),
});

export const api = {
  consent: () => call<Consent>("/api/v1/consent/current"),
  createScan: (captureMethod: "self_rotation" | "assisted_multi_angle", consentVersion: string, idempotencyKey: string,
    upperBodyProfile: UpperBodyProfile = "both", headwearWorn = false) =>
    call<{ id: string; status: string }>(
      "/api/v1/scans",
      json(
        {
          capture_method: captureMethod,
          upper_body_profile: upperBodyProfile,
          headwear_worn: headwearWorn,
          consent: { consent_version: consentVersion, accepted: true, adult_confirmed: true,
            purposes: ["measurement", "share_with_tailor"], model_training: false },
        },
        { "Idempotency-Key": idempotencyKey },
      ),
    ),
  calibrate: (scanId: string, heightCm: number | null, verified: boolean, tape: { measurement_id: string; value_cm: number }[]) =>
    call(`/api/v1/scans/${scanId}/calibrate`, json({ known_height_cm: heightCm, height_verified: verified, tape_measurements: tape })),
  upload: (scanId: string, blob: Blob, filename: string) => {
    const fd = new FormData();
    fd.append("file", blob, filename);
    return call(`/api/v1/scans/${scanId}/upload`, { method: "POST", body: fd });
  },
  process: (scanId: string) => call<{ status: string; quality_status: string }>(`/api/v1/scans/${scanId}/process`, { method: "POST" }),
  quality: (scanId: string) => call<QualityReport>(`/api/v1/scans/${scanId}/quality`),
  measurements: (scanId: string) => call<MeasurementsResponse>(`/api/v1/scans/${scanId}/measurements`),
  deleteScan: (scanId: string) => call<void>(`/api/v1/scans/${scanId}`, { method: "DELETE" }),
};
