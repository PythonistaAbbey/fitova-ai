# FITOVA AI: Design System v0.1

Premium fashion house meets world-class AI lab: calm, precise, luxurious. The scientific status of every number is
always visible, and decoration never competes with data.

## Brand

- **Name:** FITOVA AI (wordmark: "FITOVA" in Sora SemiBold, wide tracking, plus "AI" in Digital Mint)
- **Tagline:** Perfect Fit. Anywhere.
- **Parent:** Pristine Build ("FITOVA AI by Pristine Build" in footers and legal text)
- **Sub-brands:** Fitova Scan · Fitova Studio · Fitova Fit · Fitova Pattern · Fitova Connect · Fitova Enterprise ·
  Fitova API. Format: "Fitova" in Sora SemiBold + product name in Manrope Medium. They share the F-mark, and each
  gets a single accent glyph in the app header only.
- **Logo** (`brand/fitova-logo.svg`, `brand/fitova-icon.svg`): an F letterform whose stem carries tape-measure
  markings in Luxury Gold, an open scanning ring and a dotted cross-section plane in Digital Mint, and a gold scan
  node. It reads as tailoring (tape), body scanning (ring) and measurement (the section line a circumference is taken
  on). Clear space: the height of the F's top arm on all sides. Minimum size: 24 px icon, 120 px wordmark.
  The SVG text uses web fonts. Convert the wordmark to outlines for print and app-store assets.
- **Domain:** `fitovaai.com` (primary; registration pending). Hostnames: `fitovaai.com` / `www` (marketing site),
  `app.fitovaai.com` (customer and tailor PWA), `api.fitovaai.com` (API), `docs.fitovaai.com` (API docs),
  `status.fitovaai.com`. Email: `hello@`, `support@`, `privacy@`, `security@fitovaai.com`.
- Trademark clearance is still in progress. Treat the brand as provisional until cleared.

## Inclusive design

- Copy is gender-neutral ("your tailor", "clients"). Never assume the tailor's or the customer's gender.
- Imagery and illustrations show women and men in equal measure, as tailors and as clients, across skin tones,
  ages, body sizes and dress traditions (including hijab, gele and agbada). Illustrations are preferred to photos.
- Avatars in the 3D viewer are neutral and non-photorealistic, with no default "male" or "female" body template.
- Measurement labels use anatomical terms with common aliases (e.g. "Upper chest (high bust)").

## Colour

| Token | Hex | Use |
|---|---|---|
| `--fitova-navy` Midnight Navy | `#0A1423` | Dark theme background, light theme primary text, primary buttons on light |
| `--fitova-mint` Digital Mint | `#64E6CE` | AI/scan accents, focus rings, primary actions **on dark** |
| `--fitova-gold` Luxury Gold | `#D4AF37` | Premium accents, measurement ticks, approval marks; sparingly |
| `--fitova-pearl` Pearl White | `#F8FAFC` | Light theme background, text on dark |
| `--fitova-mint-ink` | `#0F766E` | Mint-family text and links **on light** (AA) |
| `--fitova-gold-ink` | `#8A6D12` | Gold-family text **on light** (AA) |

Measured WCAG contrast: Pearl on Navy 17.7:1, Mint on Navy 12.1:1, Gold on Navy 8.8:1, Navy on Mint 12.1:1,
Mint-ink on Pearl 5.2:1, Gold-ink on Pearl 4.7:1. **Mint (1.5:1) and Gold (2.0:1) on Pearl fail.** Never use them
for text or essential icons on light backgrounds; use the `-ink` variants.

### Measurement status colours (never colour alone: always an icon and a label)

| Status | Dark theme | Light theme | Icon | Label |
|---|---|---|---|---|
| Production-ready | Mint `#64E6CE` | `#0F766E` | check-circle | "Validated" |
| Review required | Gold `#D4AF37` | `#8A6D12` | eye | "Tailor review" |
| Rescan / manual | `#F59E9E` | `#B42318` | ruler | "Measure manually" |
| Demonstration data | striped neutral | striped neutral | flask | "DEMO, not a real measurement" |

## Typography

- **Sora** (headings, numerals in measurement tables, wordmark): weights 600/500. Tracking −1% at display sizes.
- **Manrope** (body, UI, labels): weights 400/500/600.
- Fonts are self-hosted (SIL OFL 1.1) via `next/font`, with `font-display: swap`.
- Scale (rem): 0.75 · 0.875 · 1 · 1.125 · 1.25 · 1.5 · 2 · 2.5 · 3.5. Body 1rem/1.6. Measurement values use tabular numerals.

## Surfaces and the "glass" language

- Glass panels: `background: rgb(10 20 35 / 0.55)` on dark, `rgb(248 250 252 / 0.7)` on light, plus
  `backdrop-filter: blur(16px) saturate(140%)`, a 1 px hairline border (`rgb(100 230 206 / 0.18)` dark,
  `rgb(10 20 35 / 0.08)` light), and radius 20 px.
- Glass only on chrome (nav, sheets, camera overlays). Data tables sit on solid surfaces for legibility.
- Fall back to solid surfaces when `prefers-reduced-transparency` is set or `backdrop-filter` is unsupported.

## Spacing, radius, motion

- 4 px base grid; spacing tokens 4, 8, 12, 16, 24, 32, 48, 64, 96.
- Radius: 8 (inputs), 14 (buttons), 20 (cards/panels), full (chips).
- Motion: 160 ms (micro), 240 ms (panels), 400 ms (page), with `cubic-bezier(0.2, 0.8, 0.2, 1)`. Respect
  `prefers-reduced-motion` and no parallax on data.

## Camera overlay (guided capture)

- Silhouette guide frame in Mint at 60% opacity. It turns Gold while adjusting and solid Mint when the frame passes.
- One instruction at a time, large (≥ 20 px), on a glass pill at the top. Audio guidance mirrors the text.
- A rotation progress ring shows the views captured (front, diagonals, sides, back) as segments.
- Never show raw landmarks to customers. Tailors can toggle them in the 3D viewer.

## Components (shadcn/ui based, themed)

Button (primary, secondary, ghost, destructive), Input, Select, Tabs, Sheet, Dialog, Toast, Badge (status), Card
(glass/solid), DataTable (measurement table with status column, cm/in toggle, method tooltip), Stepper (capture flow),
CameraOverlay, RotationProgress, CalibrationCard, ConsentPanel, AvatarViewer (Three.js, with a mandatory
"Fitted mesh / Approximate / Illustrative" label).

## Tokens

`brand/tokens/fitova.css` (CSS variables, light + dark) and `brand/tokens/tailwind-preset.js`.
