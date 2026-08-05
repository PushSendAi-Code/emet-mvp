# Emet Pitch Deck — Design System

A dark, premium, editorial investor deck. Restraint over decoration. Think Linear's
dark surfaces + a private-equity memo's confidence. One accent per slide, generous
negative space, hairline structure, monospace labels.

## 1. Tokens

**Color**
- `--bg`        `#07090f`   page (near-black, slight blue)
- `--bg-2`      `#0d131f`   raised panel
- `--bg-3`      `#131c2b`   inset / chip
- `--line`      `#1f2a3a`   hairline borders
- `--line-2`    `#2b3purple` (use `#2b3a4f`) stronger divider
- `--ink`       `#eef2f8`   primary text
- `--muted`     `#8593a8`   secondary text
- `--dim`       `#55617a`   tertiary / eyebrow
- `--teal`      `#2dd4bf`   primary accent (trust, verified)
- `--teal-dim`  `#153f39`   teal wash background
- `--gold`      `#d4a24c`   secondary accent (evidence, the ask)
- `--red`       `#f4635e`   risk / blocked / problem
- `--amber`     `#e8a33d`   partial / caution

**Type** — Inter (display + body), IBM Plex Mono (eyebrows, labels, data)
- Display XL `clamp(44px, 6vw, 88px)` / 700 / -0.03em — cover + statement slides
- Display L  `clamp(32px, 4vw, 52px)` / 650 / -0.02em — slide headlines
- Body L     `20px` / 400 / 1.5 — lead paragraphs
- Body       `16px` / 400 / 1.55
- Label/mono `12px` / 500 / 0.14em uppercase — eyebrows, tags, axis
- Data XL    `clamp(40px, 5vw, 72px)` / 700 mono — big metrics

**Space** — 8px base rhythm. Slide padding `64px` (desktop). Section gap `40px`.
**Radius** — `14px` panels, `8px` chips, `999px` pills.
**Border** — hairline `1px solid var(--line)`. Never heavy.

## 2. Slide primitives (reuse — do not one-off)

- `.slide` — 16:9, `aspect-ratio:16/9`, flex column, padding 64px, one per screen/page.
- `.eyebrow` — mono label + index (e.g. `02 — THE PROBLEM`), teal or dim.
- `.headline` — Display L.
- `.lead` — Body L, muted, max 62ch.
- `.stat` — big mono number + caption. For metric grids.
- `.card` — bg-2, hairline, radius-14, padding 24–28px.
- `.pill` — bg-3 chip, mono, for tags (MODEL-AGNOSTIC etc.).
- `.rule` — hairline divider.
- `.kicker-num` — large faint slide number, bottom-right watermark.

## 3. Motion & rules
- Print/PDF target: each `.slide` = one landscape page. No content split across pages.
- Icons: inline SVG line icons (1.5px stroke), teal. **No emoji.**
- One accent color foregrounded per slide; others recede.
- Charts: bars in teal, hairline axes, mono labels. No gridlines clutter.
- Every number on a data slide must be one we can defend (measured or sourced).

## 4. Honesty constraint (product-specific)
This deck must not repeat the old deck's indefensible claims. No "+250ms". No "12% of
model spend". No invented traction. Lead with the real insight (evidence > detection),
real measured numbers (87% verifier precision, 5 providers, 2.5s), and honest market
framing. Confidence comes from what is actually built, not from inflation.
