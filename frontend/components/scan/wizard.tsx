"use client";
import { useEffect, useState } from "react";
import { CalibrateStep } from "./calibrate-step";
import { CaptureStep } from "./capture-step";
import { ConsentStep } from "./consent-step";
import { PrepareStep, type CaptureMethod } from "./prepare-step";
import { SubmitStep } from "./submit-step";

const STEPS = ["Consent", "Prepare", "Calibrate", "Capture", "Results"] as const;

export function ScanWizard() {
  const [step, setStep] = useState(0);
  const [scanId, setScanId] = useState<string | null>(null);
  const [consentVersion, setConsentVersion] = useState<string | null>(null);
  const [method, setMethod] = useState<CaptureMethod>("self_rotation");
  const [video, setVideo] = useState<{ blob: Blob; filename: string; complete: boolean } | null>(null);
  useEffect(() => {
    window.scrollTo({ top: 0 });
  }, [step]);

  return (
    <div className="mx-auto max-w-3xl px-4 pt-8">
      <ol className="mb-8 flex items-center gap-2 text-xs font-semibold sm:text-sm" aria-label="Scan steps">
        {STEPS.map((s, i) => (
          <li key={s} className="flex flex-1 flex-col gap-1.5" aria-current={i === step ? "step" : undefined}>
            <span className={`h-1 rounded-full ${i <= step ? "bg-mint-ink dark:bg-mint" : "bg-navy/10 dark:bg-pearl/15"}`} />
            <span className={i === step ? "" : "opacity-50"}>{s}</span>
          </li>
        ))}
      </ol>
      {step === 0 && <ConsentStep onDone={(v) => { setConsentVersion(v); setStep(1); }} />}
      {step === 1 && consentVersion && (
        <PrepareStep consentVersion={consentVersion} method={method} onMethod={setMethod}
          onDone={(id) => { setScanId(id); setStep(2); }} />
      )}
      {step === 2 && scanId && <CalibrateStep scanId={scanId} onDone={() => setStep(3)} />}
      {step === 3 && (
        <CaptureStep method={method} onBack={() => setStep(1)}
          onDone={(v) => { setVideo(v); setStep(4); }} />
      )}
      {step === 4 && scanId && video && (
        <SubmitStep scanId={scanId} video={video} onRetake={() => { setVideo(null); setStep(3); }} />
      )}
    </div>
  );
}
