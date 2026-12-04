---
name: print-forms-and-nametags
description: Builds Hancom-safe A4 .docx and print-ready .pdf ministry printouts — 8-up name tags with hole-punch top margins and JLJ logo, 2-up cut-line application forms with logo-embedded QR codes, 4-up team/room signs, single-page rosters, and lodging sign-in tables. Use when creating or fixing church printouts, name tags, event rosters, paper application forms, room signs, or lodging check-in sheets — including "이름표 만들어줘", "명찰 8분할", "신청서 A4 2장", "조별 팻말", "숙소 배정표", "명단 한장에", "한컴에서 넘쳐", or "한장안에 안들어가".
---

# Hancom-Safe Ministry Print Layouts (.docx & .pdf)

Generates exact A4 `.docx` documents engineered to open cleanly in **Hancom 한글 (HWP/Word compatibility)**, Microsoft Word, and LibreOffice without spilling onto a stray page 2. Uses the bundled deterministic builder `scripts/build_print_layout.py` for all geometry, fixed row heights, cut lines, ZWJ floor-label protection, and page-overflow verification.

## Preset Decision Tree

Choose the preset that matches the deliverable:

| Deliverable | Preset (`--preset`) | Orientation | Grid / Capacity | Key Structural Guard |
| --- | --- | --- | --- | --- |
| **8-up Name Tags (명찰)** | `nametags_8up` | A4 Portrait | 2 × 4 cards (8/page) | 14 mm top hole-punch safe zone + JLJ logo + dashed cut lines |
| **2-up Application Forms (현장 신청서)** | `form_2up` | A4 Portrait | 1 × 2 halves (2/page) | Dashed center cut line + optional logo-embedded QR code |
| **4-up Team / Room Signs (조별·방 팻말)** | `team_signs_4up` | A4 Landscape | 2 × 2 quadrants (4/page) | Large bold display text + ZWJ protection on `1층`/`1조` |
| **1-Page Roster (단면 명단표)** | `roster_1page` | A4 Portrait (or Landscape) | Auto-fitted single-page table | Exact row-height math + hard overflow rejection |
| **Lodging Sign-In Table (숙소 배정·체크인표)** | `lodging_table` | A4 Portrait | Room / occupants / key-sign cols | Fixed column widths + ZWJ on floor numbers (`2층`, `3층`) |

For exact millimeter dimensions, Hancom XML quirks, and QR logo composition specs, read [references/hancom-print-rules.md](references/hancom-print-rules.md) before customizing geometry.

## Workflow

```
Print Layout Progress:
- [ ] 1. Confirm preset, source data (Excel/Form/copy), logo/QR assets, and page budget
- [ ] 2. Prepare JSON spec file (zero typos, exact Korean/English names)
- [ ] 3. (If QR needed) Generate logo-embedded QR PNG via scripts/build_print_layout.py make-qr
- [ ] 4. Build & verify .docx via scripts/build_print_layout.py build
- [ ] 5. Export print-ready .pdf (LibreOffice headless) and visually inspect rendered PNGs
- [ ] 6. Deliver both .docx (editable in Hancom/Word) and .pdf (locked print master)
```

### Step 1: Gather Inputs & Brand Assets

- **JLJ Logo**: If the official logo is needed and not already on disk, fetch its public URL via `manage-brand-assets({ action: "list" })` (or use a user-supplied local PNG).
- **QR Destination**: For `form_2up`, shorten the target Form/URL via `create-short-url` first so the QR matrix stays low-density and scannable on small paper slips.
- **Data Integrity**: Verify exact attendee names, roles, team/room numbers, and phone formatting before writing the JSON spec.

### Step 2: Prepare the JSON Spec

Write a clean JSON file (e.g. `layout_spec.json`). Minimal shape per preset:

```json
{
  "preset": "nametags_8up",
  "title": "2026 필리핀 단기선교 명찰",
  "event_subtitle": "Just Like Jesus Ministries",
  "logo_path": "/path/to/jlj-logo.png",
  "items": [
    { "name": "홍길동", "en_name": "GILDONG HONG", "role": "선교팀원", "group": "1조 · 2층" }
  ]
}
```

Preset-specific keys (`form_2up` uses `fields` + `qr_path` + `qr_caption` + `notice`; `team_signs_4up` uses `items[{ headline, subline, footer }]`; `roster_1page` uses `columns` + `rows`; `lodging_table` uses `columns` + `rows` + `floor_note`). Run `python3 scripts/build_print_layout.py --help` or check [references/hancom-print-rules.md](references/hancom-print-rules.md) for full JSON schemas.

### Step 3: Optional Logo-Embedded QR Code (`form_2up`)

When a form needs a QR code with the JLJ logo centered inside:

```bash
python3 scripts/build_print_layout.py make-qr \
  --url "https://t.jljm.org/abc" \
  --output qr_form.png \
  --logo /path/to/jlj-logo.png
```

Requires `qrcode` and `Pillow` (`pip install qrcode pillow`). Uses Error Correction `H` (30% recovery) and caps the center logo at 20% of QR width with a white quiet pad so every phone camera scans reliably.

### Step 4: Build & Auto-Verify `.docx`

Always invoke the bundled script through `python3` (never by bare path):

```bash
python3 scripts/build_print_layout.py build \
  --spec layout_spec.json \
  --output output.docx
```

The script automatically:
- Enforces A4 page size (`210 × 297 mm`), fixed table layout (`w:tblLayout w:type="fixed"`), matching `w:tblGrid` + `w:tcW`, and exact row heights (`w:trHeight w:hRule="exact"`).
- Inserts a 1 pt trailing paragraph after full-page tables so Hancom/Word never generates an empty overflow page.
- Applies ZWJ (`\u200d`) protection to floor/team tokens (`1층` → `1\u200d층`, `2층`, `3층`, `B1층`, `1조`) to prevent Hancom glyph-wrap bugs.
- **Runs single-page overflow verification** against the A4 printable height budget (minus 2.0 mm Hancom safety slack) and **exits non-zero** if any page would overflow.

To re-verify an existing generated `.docx` standalone:

```bash
python3 scripts/build_print_layout.py verify --docx output.docx
```

### Step 5: PDF Export & Visual Inspection

Whenever `soffice` / `libreoffice` and `pdftoppm` are available in the runtime, render and visually inspect EVERY page before delivering:

```bash
soffice --headless --convert-to pdf output.docx --outdir .
pdftoppm -png -r 150 output.pdf page_preview
```

Check every rendered PNG against the verification checklist below. If a cell wraps or looks tight, reduce font size or row height in the JSON spec and re-run Step 4 — never ship unverified printouts.

## Pre-Delivery Verification Checklist

- [ ] `scripts/build_print_layout.py build` exited `0` with `OVERFLOW CHECK: PASS` on every page.
- [ ] Expected exact page count matches (e.g., 16 name tags = 2 pages, 1 roster = 1 page, 2-up form = 1 page — zero blank trailing pages).
- [ ] `nametags_8up`: top 14 mm hole-punch clearance is empty above logo/text; names do not collide with cut lines.
- [ ] `form_2up`: center cut line cleanly divides top and bottom halves; QR code is scannable and crisp.
- [ ] Korean text (`1층`, `2층`, attendee names, dates, phone numbers) has zero broken wrapping or typos.
- [ ] Delivered BOTH `.docx` (for staff edits in Hancom/Word) and `.pdf` (for exact print output) when PDF export is available.

## References

- **Hancom 한글 print pitfalls, exact A4 preset dimensions & JSON schemas** — read [references/hancom-print-rules.md](references/hancom-print-rules.md) when building a custom layout or troubleshooting Hancom spacing/overflow issues.
