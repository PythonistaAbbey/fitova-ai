import Link from "next/link";
import { FitovaMark } from "@/components/logo";

const products = [
  ["Fitova Scan", "Guided phone capture with a live AI assistant and calibrated measurement."],
  ["Fitova Studio", "The tailor's workspace: review, correct and approve every measurement."],
  ["Fitova Fit", "Templates from agbada and abaya to iro and buba, dresses and suits, with fit allowances kept separate."],
  ["Fitova Connect", "Secure invitations and consent-based sharing between customer and tailor."],
];

const principles = [
  ["Fully clothed, for everyone", "Close-fitting everyday clothes, headscarf welcome. No undressing, no intimate photos."],
  ["Honest numbers", "Every value shows its method, calibration and whether a tailor must confirm it."],
  ["Private by design", "Live guidance runs on your phone. Raw video is deleted automatically after processing."],
];

export default function Home() {
  return (
    <div className="overflow-x-clip px-4">
      <section className="relative mx-auto max-w-6xl pt-16 pb-20 sm:pt-24">
        <div aria-hidden className="pointer-events-none absolute -top-24 right-[-10%] h-[520px] w-[520px] rounded-full bg-mint/20 blur-3xl dark:bg-mint/10" />
        <div className="relative grid items-center gap-12 md:grid-cols-[1.2fr_1fr]">
          <div>
            <p className="premium mb-4 text-sm font-semibold uppercase tracking-[0.25em]">Digital tailoring · Pristine Build</p>
            <h1 className="font-display text-4xl leading-[1.1] font-semibold tracking-tight sm:text-6xl">
              Perfect fit.<br /><span className="accent">Anywhere.</span>
            </h1>
            <p className="mt-6 max-w-xl text-lg opacity-80">
              FITOVA AI turns a short guided phone video into tailoring measurements your tailor can trust, review and
              approve, wherever in the world you both are.
            </p>
            <div className="mt-8 flex flex-wrap gap-3">
              <Link href="/scan/new" className="btn-primary">Start a scan</Link>
              <Link href="/how-it-works" className="btn-secondary">How it works</Link>
            </div>
            <p className="mt-6 max-w-xl text-sm opacity-60">
              Early development build: scan capture and quality checks work today. Measurements will be released
              per measurement only after they pass our published validation study.
            </p>
          </div>
          <div className="glass mx-auto flex aspect-square w-full max-w-sm items-center justify-center p-10">
            <FitovaMark size={260} />
          </div>
        </div>
      </section>

      <section className="mx-auto grid max-w-6xl gap-4 sm:grid-cols-3">
        {principles.map(([t, d]) => (
          <div key={t} className="glass p-6">
            <h2 className="font-display text-lg font-semibold">{t}</h2>
            <p className="mt-2 opacity-75">{d}</p>
          </div>
        ))}
      </section>

      <section className="mx-auto mt-20 max-w-6xl">
        <h2 className="font-display text-2xl font-semibold sm:text-3xl">One platform for every tailor and every client</h2>
        <p className="mt-2 max-w-2xl opacity-75">Womenswear, menswear and everything in between. Bust-based or chest-based measurements, chosen by the garment and the client, never assumed.</p>
        <div className="mt-6 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {products.map(([t, d]) => (
            <div key={t} className="rounded-[20px] border border-navy/10 p-6 dark:border-pearl/10">
              <h3 className="font-display font-semibold"><span className="premium">Fitova</span> {t.replace("Fitova ", "")}</h3>
              <p className="mt-2 text-sm opacity-75">{d}</p>
            </div>
          ))}
        </div>
      </section>
    </div>
  );
}
