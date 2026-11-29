/** FITOVA F-mark: F letterform, tape-measure ticks, scanning ring and cross-section plane. */
export function FitovaMark({ size = 36, title = "FITOVA AI" }: { size?: number; title?: string }) {
  const ticks = [144, 168, 192, 216, 240, 264, 288, 312, 336, 360];
  return (
    <svg width={size} height={size} viewBox="0 0 512 512" role="img" aria-label={title}>
      <rect width="512" height="512" rx="112" fill="#0A1423" />
      <circle cx="256" cy="256" r="178" fill="none" stroke="#64E6CE" strokeWidth="7" strokeLinecap="round"
        strokeDasharray="840 278" transform="rotate(-38 256 256)" />
      <line x1="96" y1="318" x2="416" y2="318" stroke="#64E6CE" strokeWidth="3" strokeDasharray="2 10" opacity="0.75" />
      <rect x="206" y="134" width="40" height="246" rx="6" fill="#F8FAFC" />
      <rect x="206" y="134" width="138" height="40" rx="6" fill="#F8FAFC" />
      <rect x="206" y="236" width="100" height="36" rx="6" fill="#F8FAFC" />
      <g stroke="#D4AF37" strokeWidth="5" strokeLinecap="round">
        {ticks.map((y, i) => <line key={y} x1={i % 5 === 0 ? 160 : 176} y1={y} x2={192} y2={y} />)}
      </g>
      <circle cx="368" cy="154" r="9" fill="#D4AF37" />
    </svg>
  );
}

export function FitovaWordmark() {
  return (
    <span className="flex items-center gap-2.5">
      <FitovaMark size={34} />
      <span className="font-display text-lg font-semibold tracking-[0.18em]">
        FITOVA<span className="accent ml-1.5 font-normal">AI</span>
      </span>
    </span>
  );
}
