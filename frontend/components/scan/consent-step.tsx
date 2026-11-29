"use client";
import { useEffect, useState } from "react";
import { api, type Consent } from "@/lib/api";

export function ConsentStep({ onDone }: { onDone: (consentVersion: string) => void }) {
  const [consent, setConsent] = useState<Consent | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [agree, setAgree] = useState(false);
  const [adult, setAdult] = useState(false);

  useEffect(() => {
    api.consent().then(setConsent).catch((e) => setError(`Can't reach the FITOVA service: ${e.message}`));
  }, []);

  const submit = () => {
    if (consent) onDone(consent.consent_version);
  };

  return (
    <section className="glass p-6 sm:p-8">
      <h1 className="font-display text-2xl font-semibold">Before we start</h1>
      <p className="mt-2 opacity-80">Please read how your scan is used. Nothing is recorded until you start the capture.</p>
      {consent ? (
        <ul className="mt-6 list-disc space-y-2 pl-5">
          {consent.summary.map((s) => <li key={s}>{s}</li>)}
        </ul>
      ) : !error && <p className="mt-6 opacity-60">Loading…</p>}
      <div className="mt-6 space-y-3">
        <label className="flex items-start gap-3">
          <input type="checkbox" className="mt-1 h-5 w-5 accent-[#0F766E]" checked={adult} onChange={(e) => setAdult(e.target.checked)} />
          <span>I am 18 or older.</span>
        </label>
        <label className="flex items-start gap-3">
          <input type="checkbox" className="mt-1 h-5 w-5 accent-[#0F766E]" checked={agree} onChange={(e) => setAgree(e.target.checked)} />
          <span>I agree to FITOVA processing my scan to estimate body measurements and sharing them with the tailor I choose.</span>
        </label>
        <p className="text-sm opacity-60">Using your scan to improve our models is a separate choice. It is off, and this build never asks for it.</p>
      </div>
      {error && <p role="alert" className="mt-4 text-danger dark:text-danger-soft">{error}</p>}
      <button className="btn-primary mt-6 w-full sm:w-auto" disabled={!agree || !adult || !consent} onClick={submit}>
        I agree, continue
      </button>
      {consent && <p className="mt-3 text-xs opacity-50">Consent version {consent.consent_version}</p>}
    </section>
  );
}
