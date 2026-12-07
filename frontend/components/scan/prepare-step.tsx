"use client";
import { useState } from "react";
import { api, type UpperBodyProfile } from "@/lib/api";

export type CaptureMethod = "self_rotation" | "assisted_multi_angle";

const checklist = [
  "Wear close-fitting, non-compressive clothing: for example leggings or fitted trousers with a fitted long-sleeve top.",
  "Wearing a skirt, abaya, robe or loose trousers? Your lengths can still be measured, but hip and leg measurements will need a tape measure. Stand with your feet slightly apart.",
  "If you normally wear a bra, wear your usual everyday one (not padded or sports). Bust measurements depend on it.",
  "A close-fitting hijab or headscarf is welcome. Tuck in loose ends so your neck and shoulders are visible.",
  "Remove shoes, jackets, bags, belts and bulky accessories. Tie back long hair.",
  "Stand in front of a plain wall that contrasts with your clothes, with nothing around you.",
  "Make the room evenly bright. Avoid a window directly behind you.",
  "Place the phone upright at about waist height, about 2 metres away, on a stable surface. Your whole body should fill most of the screen.",
  "Keep your whole body visible, head to feet. Stand relaxed, arms slightly away from your body. Breathe normally.",
];

const PROFILES: [UpperBodyProfile, string, string][] = [
  ["bust", "Bust-based", "Full bust, underbust and bust points: usual for fitted bodices, dresses and blouses."],
  ["chest", "Chest-based", "Chest girth at the armpits: usual for shirts, suits and kaftans."],
  ["both", "Both", "Take both. Your tailor uses whichever the garment needs."],
];

export function PrepareStep({ consentVersion, method, onMethod, onDone }: {
  consentVersion: string; method: CaptureMethod; onMethod: (m: CaptureMethod) => void; onDone: (scanId: string) => void;
}) {
  const [profile, setProfile] = useState<UpperBodyProfile>("both");
  const [headwear, setHeadwear] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const submit = async () => {
    setBusy(true);
    setError(null);
    try {
      const scan = await api.createScan(method, consentVersion, crypto.randomUUID(), profile, headwear);
      onDone(scan.id);
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  };

  const option = (active: boolean) => `cursor-pointer rounded-[14px] border p-4 ${active
    ? "border-mint-ink bg-mint-ink/5 dark:border-mint dark:bg-mint/10" : "border-navy/15 dark:border-pearl/15"}`;

  return (
    <section className="glass p-6 sm:p-8">
      <h1 className="font-display text-2xl font-semibold">Get ready</h1>
      <ul className="mt-5 space-y-3">
        {checklist.map((c) => (
          <li key={c} className="flex gap-3"><span aria-hidden className="accent mt-0.5">✓</span><span>{c}</span></li>
        ))}
      </ul>

      <fieldset className="mt-8">
        <legend className="font-display font-semibold">Upper-body measurements</legend>
        <p className="mt-1 text-sm opacity-70">Choose what suits the clothes you have made. You can change this with your tailor later.</p>
        <div className="mt-3 grid gap-3 sm:grid-cols-3">
          {PROFILES.map(([v, t, d]) => (
            <label key={v} className={option(profile === v)}>
              <input type="radio" name="profile" value={v} className="sr-only" checked={profile === v} onChange={() => setProfile(v)} />
              <span className="font-semibold">{t}</span>
              <span className="mt-1 block text-sm opacity-75">{d}</span>
            </label>
          ))}
        </div>
      </fieldset>

      <label className="mt-6 flex items-start gap-3">
        <input type="checkbox" className="mt-1 h-5 w-5 accent-[#0F766E]" checked={headwear} onChange={(e) => setHeadwear(e.target.checked)} />
        <span>I'll wear a hijab, headscarf or other head covering. <span className="opacity-70">Your tailor will be asked to confirm neck measurements.</span></span>
      </label>

      <fieldset className="mt-8">
        <legend className="font-display font-semibold">How will you capture?</legend>
        <div className="mt-3 grid gap-3 sm:grid-cols-2">
          {([
            ["self_rotation", "On my own", "Prop the phone up and turn slowly on the spot. Nobody else needs to be in the room."],
            ["assisted_multi_angle", "With a helper", "Someone you're comfortable with films you from all sides while you stay still."],
          ] as const).map(([v, t, d]) => (
            <label key={v} className={option(method === v)}>
              <input type="radio" name="method" value={v} className="sr-only" checked={method === v} onChange={() => onMethod(v)} />
              <span className="font-semibold">{t}</span>
              <span className="mt-1 block text-sm opacity-75">{d}</span>
            </label>
          ))}
        </div>
      </fieldset>
      {error && <p role="alert" className="mt-4 text-danger dark:text-danger-soft">{error}</p>}
      <button className="btn-primary mt-8" onClick={submit} disabled={busy}>{busy ? "Saving…" : "Continue"}</button>
    </section>
  );
}
