"use client";
import { useEffect, useMemo, useState } from "react";
import { api, type MeasurementsResponse, type QualityReport } from "@/lib/api";

type Stage = "review" | "uploading" | "processing" | "done" | "deleted" | "error";

const STATUS_COPY: Record<QualityReport["status"], { title: string; cls: string; body: string }> = {
  pass: { title: "Scan accepted", cls: "accent", body: "Your scan passed every quality check." },
  pass_with_warnings: { title: "Scan accepted with notes", cls: "premium", body: "Your scan is usable. A few things could be better next time." },
  fail: { title: "Please scan again", cls: "text-danger dark:text-danger-soft", body: "Your scan did not meet the quality requirements. Here's what to change:" },
};

export function SubmitStep({ scanId, video, onRetake }: {
  scanId: string; video: { blob: Blob; filename: string; complete: boolean }; onRetake: () => void;
}) {
  const [stage, setStage] = useState<Stage>("review");
  const [error, setError] = useState<string | null>(null);
  const [quality, setQuality] = useState<QualityReport | null>(null);
  const [measurements, setMeasurements] = useState<MeasurementsResponse | null>(null);
  const url = useMemo(() => URL.createObjectURL(video.blob), [video.blob]);
  useEffect(() => () => URL.revokeObjectURL(url), [url]);

  const submit = async () => {
    setError(null);
    try {
      setStage("uploading");
      await api.upload(scanId, video.blob, video.filename);
      setStage("processing");
      await api.process(scanId);
      const [q, m] = await Promise.all([api.quality(scanId), api.measurements(scanId)]);
      setQuality(q);
      setMeasurements(m);
      setStage("done");
    } catch (e) {
      setError((e as Error).message);
      setStage("error");
    }
  };

  const remove = async () => {
    try {
      await api.deleteScan(scanId);
      setStage("deleted");
    } catch (e) {
      setError((e as Error).message);
    }
  };

  if (stage === "deleted") {
    return (
      <section className="glass p-8 text-center">
        <h1 className="font-display text-2xl font-semibold">Scan deleted</h1>
        <p className="mt-2 opacity-80">Your video and all data from this scan have been removed.</p>
      </section>
    );
  }

  if (stage === "done" && quality) {
    const s = STATUS_COPY[quality.status];
    const issues = quality.issues.filter((i) => i.code !== "not_assessed" || i.severity === "blocking");
    const notAssessed = quality.issues.filter((i) => i.code === "not_assessed");
    const stats = quality.stats as { duration_s?: number; frames_sampled?: number; orientation_bins?: string[] };
    return (
      <section className="space-y-4">
        <div className="glass p-6 sm:p-8">
          <h1 className={`font-display text-2xl font-semibold ${s.cls}`}>{s.title}</h1>
          <p className="mt-2 opacity-80">{s.body}</p>
          {issues.length > 0 && (
            <ul className="mt-4 space-y-2">
              {issues.map((i, k) => (
                <li key={k} className="flex gap-3">
                  <span aria-hidden className={i.severity === "blocking" ? "text-danger dark:text-danger-soft" : "premium"}>●</span>
                  <span>{i.guidance}{i.detail && <span className="block text-sm opacity-60">{i.detail}</span>}</span>
                </li>
              ))}
            </ul>
          )}
          <dl className="mt-6 grid grid-cols-3 gap-3 text-sm">
            <div><dt className="opacity-60">Duration</dt><dd className="font-display text-lg tabular-nums">{stats.duration_s ?? "–"} s</dd></div>
            <div><dt className="opacity-60">Frames checked</dt><dd className="font-display text-lg tabular-nums">{stats.frames_sampled ?? "–"}</dd></div>
            <div><dt className="opacity-60">Views seen</dt><dd className="font-display text-lg tabular-nums">{stats.orientation_bins?.length ?? 0}/8</dd></div>
          </dl>
          {notAssessed.length > 0 && (
            <p className="mt-4 text-xs opacity-60">Not checked yet: {notAssessed.map((i) => i.detail).join("; ")}.</p>
          )}
        </div>
        <div className="glass p-6 sm:p-8">
          <h2 className="font-display text-xl font-semibold">Measurements</h2>
          {measurements && measurements.measurements.length === 0 ? (
            <p className="mt-2 opacity-80">
              Not available yet. The 3D measurement engine is still in development, and FITOVA never shows estimated numbers it
              can't stand behind.
            </p>
          ) : (
            <p className="mt-2 opacity-80">{measurements?.measurements.length} measurements received.</p>
          )}
        </div>
        <div className="flex flex-wrap gap-3">
          {quality.status === "fail" && <button className="btn-primary" onClick={onRetake}>Scan again</button>}
          <button className="btn-secondary" onClick={remove}>Delete this scan</button>
        </div>
        {error && <p role="alert" className="text-danger dark:text-danger-soft">{error}</p>}
      </section>
    );
  }

  return (
    <section className="glass p-6 sm:p-8">
      <h1 className="font-display text-2xl font-semibold">Review your recording</h1>
      {!video.complete && (
        <p className="premium mt-2">Not every angle was captured. You can still submit, but the scan will probably need to be redone.</p>
      )}
      <video src={url} controls playsInline className="mx-auto mt-4 max-h-[55dvh] rounded-[14px] bg-navy" />
      {error && <p role="alert" className="mt-4 text-danger dark:text-danger-soft">{error}</p>}
      <div className="mt-6 flex flex-wrap gap-3">
        <button className="btn-primary" onClick={submit} disabled={stage === "uploading" || stage === "processing"}>
          {stage === "uploading" ? "Uploading…" : stage === "processing" ? "Checking quality…" : stage === "error" ? "Try again" : "Submit scan"}
        </button>
        <button className="btn-secondary" onClick={onRetake} disabled={stage === "uploading" || stage === "processing"}>Retake</button>
      </div>
      <p className="mt-3 text-sm opacity-60">
        Raw video is deleted automatically within 72 hours of upload, or straight away if you delete the scan.
      </p>
    </section>
  );
}
