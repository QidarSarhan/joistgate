# Archwright v3 verification

The English and Arabic pages share a cyanotype blueprint. The hero is a full-width drawing sheet with a mono-led English headline, a four-gate pipeline, and a recorded rejection set as a drawing note beneath the first gate. Arabic mirrors the drawing and uses a system Arabic face for headings. The CLI excerpt and install code stay left-to-right. The drafting grid, arch elevation, dimension arrows, numbered sheets, and footer title block carry the blueprint treatment through the package.

The review informed the finer grid, simplified keystone mark, and single scrolling install rail. The suggested invocation was absent from the README and omitted. The project evidence retains its original documented, partial, and unverified classifications.

## Contrast

WCAG relative-luminance ratios computed from the shared sRGB palette. The grid row composites the four grid layers at maximum opacity over the lighter blueprint endpoint before the fade. The threshold for normal text is **4.50:1**.

| Surface | Body `#ffffff` | Muted `#d5e5fa` | Link `#baf3ff` |
|---|---:|---:|---:|
| Blueprint `#0b3a8f` | 10.42:1 | 8.14:1 | 8.61:1 |
| Blueprint `#0a2f73` | 12.60:1 | 9.85:1 | 10.41:1 |
| Brightest calculated grid intersection | 6.77:1 | 5.29:1 | 5.59:1 |
| Panel `#102746` | 14.99:1 | 11.72:1 | 12.39:1 |
| Transcript `#142033` | 16.35:1 | 12.78:1 | 13.51:1 |

Rejection text `#ff9da8` on the transcript measures **8.29:1**. The primary CTA and selected tab use the transcript ink on the link fill at **13.51:1**.

## Sibling comparison

HSL hue and lightness are computed from the reference LockShield canvas and the sibling directions in the briefs. MENA PayOps and SheetMorph use the named v3 family anchors. MaskKeep and SchemaProof use the v2 palette anchors for their v3 plum-black and near-black green directions because v3 gives no replacement hex values. The sibling compositions below reflect the v3 brief, with LockShield measured from its existing reference page.

| Product | Canvas reference | Hue | Lightness | Hero composition |
|---|---|---:|---:|---|
| **Archwright** | `#0b3a8f` → `#0a2f73` | 218.64° → 218.86° | 30.20% → 24.51% | Full-width blueprint drawing, gate pipeline, and attached transcript |
| LockShield | `#080c18` | 225.00° | 6.27% | Side-by-side copy and terminal |
| MaskKeep | `#0c0818` | 255.00° | 6.27% | Centered redaction reveal with stacked input and output |
| MENA PayOps | `#f4ecd8` | 42.86° | 90.20% | Arabic-forward ledger table |
| SchemaProof | `#0a1006` | 96.00° | 4.31% | Full-width split diff |
| SheetMorph | `#fbf7f2` | 33.33° | 96.67% | Morphing spreadsheet table |

## Product and package checks

- Per locale, verified **4** gate labels, **5** numbered drawing sections, and **3** metrics against the site structure and product facts in `product.json`.
- Compared **4** decoded console lines per locale against `docs/demo/gate1-output.txt`. The excerpt uses source lines 1, 4, 12, and 13 in order.
- Matched both install sections to their v2 equivalents and checked all **4** listed command lines against the product README. The `QidarSarhan` placeholder is preserved.
- Exercised **5** keyboard events and all **8** tab clicks per locale in a JavaScript DOM test harness. Verified mirrored arrow navigation, wraparound, Home, End, roving tabindex, ARIA selection, and panel visibility.
- Checked page language and direction, reciprocal language links, canonical placeholders, landmarks, JSON-LD, matching inline SVG favicons, focus styles, and the reduced-motion rule. Both pages load their styles, scripts, and graphics inline.
- Parsed all **3** SVG assets as XML. The icon uses the **76 × 84** construction grid. The social card is **1200 × 630**.
- The displayed **156** test results and Python versions come from project evidence in the README. The package checks were run locally. The product suite was unavailable because this environment has no installed Python runtime.

- Headless Edge timed out during the browser check. Responsive layout remains visually unverified. Keyboard behavior was verified in the JavaScript harness.
