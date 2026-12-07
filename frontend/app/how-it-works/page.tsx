import Link from "next/link";

export const metadata = { title: "How it works" };

const steps = [
  ["Consent", "You choose what FITOVA may do with your scan. Model training is a separate opt-in, off by default."],
  ["Prepare", "Close-fitting clothes, shoes off, a plain background and even light. Prop your phone at about waist height, about 2 metres away."],
  ["Calibrate", "Enter your recently measured barefoot height. Optional tape measurements make the scale more reliable."],
  ["Capture", "Stand with arms slightly away from your body and turn slowly on the spot. The live assistant tells you if anything needs fixing."],
  ["Quality check", "Our servers check the video again. If something isn't good enough, you're told exactly what to change."],
  ["Tailor review", "Each measurement is marked Validated, Tailor review, or Measure manually. Your tailor confirms or corrects before cutting."],
];

const statuses = [
  ["Validated", "accent", "Meets accuracy criteria proven in our validation study for this exact measurement and engine version."],
  ["Tailor review", "premium", "Probably usable, but your tailor must confirm it."],
  ["Measure manually", "text-danger dark:text-danger-soft", "Not enough evidence from the scan. A tape measurement is needed."],
];

export default function HowItWorks() {
  return (
    <div className="mx-auto max-w-4xl px-4 pt-14">
      <h1 className="font-display text-4xl font-semibold">How FITOVA works</h1>
      <p className="mt-4 text-lg opacity-80">Science first: we only show a number when we can say how it was measured and how far to trust it.</p>
      <ol className="mt-10 space-y-4">
        {steps.map(([t, d], i) => (
          <li key={t} className="glass flex gap-5 p-6">
            <span className="font-display text-2xl font-semibold accent tabular-nums">{String(i + 1).padStart(2, "0")}</span>
            <div><h2 className="font-display text-lg font-semibold">{t}</h2><p className="mt-1 opacity-80">{d}</p></div>
          </li>
        ))}
      </ol>
      <h2 className="mt-14 font-display text-2xl font-semibold">What the statuses mean</h2>
      <dl className="mt-4 grid gap-4 sm:grid-cols-3">
        {statuses.map(([t, cls, d]) => (
          <div key={t} className="rounded-[20px] border border-navy/10 p-5 dark:border-pearl/10">
            <dt className={`font-display font-semibold ${cls}`}>{t}</dt>
            <dd className="mt-1 text-sm opacity-80">{d}</dd>
          </div>
        ))}
      </dl>
      <p className="mt-6 text-sm opacity-70">
        Today no measurement has reached Validated yet: the validation study has not been run. Some measurements, such as
        rise and armhole, will always need a tape because the scan can't see them.
      </p>
      <Link href="/scan/new" className="btn-primary mt-10">Start a scan</Link>
    </div>
  );
}
