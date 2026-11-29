"use client";
import { useState } from "react";
import { api } from "@/lib/api";
import { feetInchesToCm } from "@/lib/guidance";

export function CalibrateStep({ scanId, onDone }: { scanId: string; onDone: () => void }) {
  const [unit, setUnit] = useState<"cm" | "ftin">("cm");
  const [cm, setCm] = useState("");
  const [ft, setFt] = useState("");
  const [inch, setInch] = useState("");
  const [verified, setVerified] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const heightCm = unit === "cm" ? Number(cm) : feetInchesToCm(Number(ft || 0), Number(inch || 0));
  const valid = heightCm >= 90 && heightCm <= 250;

  const submit = async () => {
    setBusy(true);
    setError(null);
    try {
      await api.calibrate(scanId, heightCm, verified, []);
      onDone();
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  };

  return (
    <section className="glass p-6 sm:p-8">
      <h1 className="font-display text-2xl font-semibold">Calibration</h1>
      <p className="mt-2 opacity-80">
        A camera can't tell size from pixels alone. Your height gives the scan its real-world scale, so it needs to be accurate.
      </p>
      <div className="mt-6 flex gap-2" role="radiogroup" aria-label="Height unit">
        {(["cm", "ftin"] as const).map((u) => (
          <button key={u} role="radio" aria-checked={unit === u} onClick={() => setUnit(u)}
            className={`rounded-full px-4 py-1.5 text-sm font-semibold ${unit === u ? "bg-navy text-pearl dark:bg-mint dark:text-navy" : "border border-navy/20 dark:border-pearl/20"}`}>
            {u === "cm" ? "Centimetres" : "Feet & inches"}
          </button>
        ))}
      </div>
      <label className="mt-4 block font-semibold" htmlFor="h">Barefoot height</label>
      {unit === "cm" ? (
        <input id="h" className="field mt-2 max-w-48" inputMode="decimal" placeholder="e.g. 172.5" value={cm} onChange={(e) => setCm(e.target.value)} />
      ) : (
        <div className="mt-2 flex max-w-64 gap-2">
          <input id="h" className="field" inputMode="numeric" placeholder="ft" value={ft} onChange={(e) => setFt(e.target.value)} aria-label="Feet" />
          <input className="field" inputMode="decimal" placeholder="in" value={inch} onChange={(e) => setInch(e.target.value)} aria-label="Inches" />
        </div>
      )}
      <label className="mt-5 flex items-start gap-3">
        <input type="checkbox" className="mt-1 h-5 w-5 accent-[#0F766E]" checked={verified} onChange={(e) => setVerified(e.target.checked)} />
        <span>I measured this in the last month, barefoot, standing against a wall with a tape measure or stadiometer.</span>
      </label>
      <p className="mt-2 text-sm opacity-60">
        Without that, we treat your height as self-reported and your tailor will be asked to review more measurements.
      </p>
      <details className="mt-6 rounded-[14px] border border-navy/10 p-4 dark:border-pearl/10">
        <summary className="cursor-pointer font-semibold">Printed calibration sheet (in testing)</summary>
        <p className="mt-2 text-sm opacity-80">
          A printed sheet on the floor will give more accurate scale than height alone. It isn't used for measurements yet.
          You can print it now: check that the line at the bottom measures exactly 100 mm.
        </p>
        <a className="accent mt-2 inline-block text-sm underline" href="/calibration/fitova-charuco-v1.png" download>Download sheet (A4, print at 100%)</a>
      </details>
      {error && <p role="alert" className="mt-4 text-danger dark:text-danger-soft">{error}</p>}
      <button className="btn-primary mt-6" disabled={!valid || busy} onClick={submit}>{busy ? "Saving…" : "Continue"}</button>
    </section>
  );
}
