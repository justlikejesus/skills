# Hancom 한글 Print Layout Rules & A4 Presets

## Contents

- Why Standard Word `.docx` Overflows in Hancom 한글
- Mandatory OOXML Guardrails
- Exact A4 Preset Geometry
- JSON Spec Schemas by Preset
- QR Code + Logo Composition Rules
- Troubleshooting Hancom Display Quirks

---

## Why Standard Word `.docx` Overflows in Hancom 한글

Hancom 한글 (HWP / Hancom Office Word) computes table metrics differently from Microsoft Word:

1. **Unconstrained row heights expand**: Without `w:trHeight w:hRule="exact"`, Hancom adds default paragraph `before`/`after` spacing (often 8–10 pt) plus line-height inflation, pushing an 8-card A4 sheet onto page 2 (`"한장안에 안들어가잖아"`).
2. **Mandatory trailing paragraph after a table**: OOXML requires a `<w:p>` after every `<w:tbl>` inside `<w:body>`. If that trailing paragraph has normal 10–11 pt font size, a full-height table pushes it onto a blank page 2.
3. **Auto-sized columns shift**: Without `w:tblLayout w:type="fixed"` and explicit matching `w:tblGrid` + `w:tcW`, Hancom recalculates column widths from Korean character count.
4. **Digit + Hangul unit kerning/wrap quirk (`1층`, `2층`, `3층`)**: In centered or tight bold cells, Hancom sometimes breaks or mis-kerned ASCII digit + Korean unit pairs (`1층`, `B1층`, `3조`). Inserting Zero-Width Joiner (`U+200D`, `\u200d`) between the digit and Hangul unit (`1\u200d층`) keeps them locked cleanly in one run without adding visible space.
5. **Font fallback metric drift**: Leaving East Asian font unset causes Hancom to fall back to `바탕` or `함초롬바탕`, which is wider/taller than `맑은 고딕` (`Malgun Gothic`). Always declare `w:eastAsia`, `w:ascii`, and `w:hAnsi` explicitly.

---

## Mandatory OOXML Guardrails

`scripts/build_print_layout.py` enforces all six automatically:

| Guardrail | Exact OOXML Setting | Purpose |
| --- | --- | --- |
| A4 page size | Portrait `11906 × 16838` dxa (`210 × 297 mm`); Landscape `16838 × 11906` dxa | Prevents Letter (`8.5×11"`) accidental default |
| Safety slack | `sum(row_heights_mm) + border_overhead_mm <= printable_height_mm - 2.0` | Absorbs Hancom's ~1–2 mm table render slack |
| Fixed table layout | `<w:tblLayout w:type="fixed"/>` + matching `<w:tblGrid>` & `<w:tcW>` | Locks exact column widths in Hancom & Word |
| Exact row height | `<w:trHeight w:val="..." w:hRule="exact"/>` | Prevents cell vertical drift onto page 2 |
| 1 pt trailing anchor | `<w:sz w:val="2"/>` + `<w:spacing w:before="0" w:after="0" w:line="20" w:lineRule="exact"/>` | Prevents blank trailing page after full-page tables |
| ZWJ floor/unit bind | `re.sub(r'(\d)(층|호|조|기|반|동)', r'\1\u200d\2', text)` | Prevents Hancom `1층` awkward wrap/glyph break |

---

## Exact A4 Preset Geometry

### 1. `nametags_8up` (8-Up A4 Portrait Name Tags)
- **Page**: A4 Portrait (`210 × 297 mm`), margins Top `8 mm`, Bottom `8 mm`, Left `10 mm`, Right `10 mm`.
- **Printable area**: `190 × 281 mm`.
- **Grid**: 2 columns × 4 rows = 8 cards per page.
- **Card size**: `95.0 mm` wide × `69.0 mm` high (`4 × 69.0 = 276.0 mm` <= `281 - 2 = 279 mm` — 5 mm total breathing room, guaranteed 1-page fit!).
- **Top hole-punch clearance**: Top cell margin `14 mm` (14 mm clear zone at top of every card so a lanyard slot/round punch at 6–10 mm from the top edge never touches the JLJ logo or name).
- **Cut lines**: Dashed gray (`#999999`, `sz=6`) borders around every card.

### 2. `form_2up` (2-Up A4 Portrait Paper Application Form)
- **Page**: A4 Portrait (`210 × 297 mm`), margins Top `8 mm`, Bottom `8 mm`, Left `12 mm`, Right `12 mm`.
- **Printable area**: `186 × 281 mm`.
- **Layout**: Top form (`135 mm`) + Cut-line separator row (`6 mm`, dashed horizontal rule + `✂ 절취선`) + Bottom identical form (`135 mm`). Total = `276 mm` <= `279 mm`.
- **Optional QR block**: Right-aligned `26 × 26 mm` QR image + short caption (`모바일 신청` / `t.jljm.org/...`) inside header band.

### 3. `team_signs_4up` (4-Up A4 Landscape Team / Room / Floor Signs)
- **Page**: A4 Landscape (`297 × 210 mm`), margins Top `8 mm`, Bottom `8 mm`, Left `10 mm`, Right `10 mm`.
- **Printable area**: `277 × 194 mm`.
- **Grid**: 2 columns × 2 rows = 4 large signs per page.
- **Card size**: `138.5 mm` wide × `95.0 mm` high (`2 × 95.0 = 190.0 mm` <= `192 mm`).
- **Typography**: Headline 32–36 pt bold, subline 16 pt, footer 10 pt.

### 4. `roster_1page` (Single-Page A4 Roster)
- **Page**: A4 Portrait (default) or Landscape (`"orientation": "landscape"`), margins Top `10 mm`, Bottom `10 mm`, Left `10 mm`, Right `10 mm`.
- **Printable height**: Portrait `277 mm` (budget `275 mm`), Landscape `190 mm` (budget `188 mm`).
- **Auto-sizing**: Title banner (`12 mm`) + Table header (`8 mm`) + `N` data rows. Row height automatically shrinks cleanly within `[5.2 mm, 9.5 mm]` to fit on 1 page; if even `5.2 mm` per row overflows 1 page, the script **refuses and exits non-zero** with the exact max rows that fit on 1 page (suggesting landscape or 2-column split).

### 5. `lodging_table` (A4 Portrait Lodging Rooming & Sign-In Sheet)
- **Page**: A4 Portrait (`210 × 297 mm`), margins Top `10 mm`, Bottom `10 mm`, Left `10 mm`, Right `10 mm`.
- **Columns** (default if omitted): `호실 (14%)`, `층/건물 (12%)`, `배정 인원 (42%)`, `인원수 (10%)`, `열쇠/체크인 서명 (22%)`.
- **Exact row height**: Default `10 mm` (wide enough for handwritten signature), automatically validated against the single-page budget unless `"allow_multipage": true` is explicitly set.

---

## JSON Spec Schemas by Preset

### `nametags_8up`
```json
{
  "preset": "nametags_8up",
  "event_subtitle": "2026 필리핀 단기선교 · JLJM",
  "logo_path": "/optional/path/logo.png",
  "items": [
    { "name": "홍길동", "en_name": "GILDONG HONG", "role": "팀장", "group": "1조 · 2층" }
  ]
}
```

### `form_2up`
```json
{
  "preset": "form_2up",
  "title": "새가족 / 집회 현장 신청서",
  "subtitle": "Just Like Jesus Ministries",
  "qr_path": "/optional/path/qr.png",
  "qr_caption": "QR 스캔 신청",
  "fields": [
    { "label": "성명", "hint": "" },
    { "label": "연락처", "hint": "010-____-____" },
    { "label": "생년월일 / 성별", "hint": "예) 1975.03.12  ( 남 / 여 )" },
    { "label": "소속 교회 / 지역", "hint": "" },
    { "label": "기도제목 / 비고", "hint": "" }
  ],
  "notice": "※ 작성하신 연락처는 집회 안내 문자 발송 용도로만 사용됩니다."
}
```

### `team_signs_4up`
```json
{
  "preset": "team_signs_4up",
  "items": [
    { "headline": "1조", "subline": "2층 소예배실", "footer": "Just Like Jesus Ministries" }
  ]
}
```

### `roster_1page`
```json
{
  "preset": "roster_1page",
  "title": "단기선교 참가자 명단",
  "subtitle": "총 24명 · 2026년 7월",
  "orientation": "portrait",
  "columns": [
    { "header": "No", "width_pct": 8, "align": "center" },
    { "header": "이름", "width_pct": 18, "align": "center" },
    { "header": "조", "width_pct": 12, "align": "center" },
    { "header": "연락처", "width_pct": 26, "align": "center" },
    { "header": "비고", "width_pct": 36, "align": "left" }
  ],
  "rows": [
    ["1", "홍길동", "1조", "010-0000-0000", "2층 배정"]
  ]
}
```

### `lodging_table`
```json
{
  "preset": "lodging_table",
  "title": "수련회 숙소 배정 및 체크인표",
  "subtitle": "광림수도원 · 2층/3층",
  "allow_multipage": false,
  "rows": [
    ["201호", "2층", "홍길동, 김은혜, 박소망", "3명", ""]
  ]
}
```

---

## QR Code + Logo Composition Rules

- Always use **Error Correction Level `H` (30% damage recovery)** whenever overlaying a logo.
- Keep the center logo square at **<= 20% of total QR width** (18% default in `make-qr`).
- Surround the logo with a **solid white quiet pad (~12% of logo size)** so QR finder/data modules never collide with dark logo strokes.
- Print size on paper: **>= 22 mm × 22 mm** (`form_2up` uses `25 mm × 25 mm`). Smaller than 18 mm hurts senior phone camera focus.

---

## Troubleshooting Hancom Display Quirks

| Symptom in Hancom 한글 | Cause | Fix |
| --- | --- | --- |
| Blank page 2 after full-page table | Trailing `<w:p>` has normal 10 pt line height | Script emits 1 pt (`w:sz="2"`, `w:line="20"`) trailing paragraph automatically |
| Bottom row cut off or pushed to page 2 | Missing `w:hRule="exact"` or insufficient slack | Keep total table height <= `printable_height_mm - 2.0`; verify via script |
| `1층` wraps as `1` + newline + `층` | Hancom ASCII-digit/Hangul run break | Script applies `\u200d` ZWJ (`1\u200d층`) by default |
| Font switches to Batang (`바탕`) | Missing `w:eastAsia` font attribute | Script sets `Malgun Gothic` on `ascii`, `hAnsi`, `eastAsia`, and `cs` |
| Cut lines invisible when printed | Border width `< 4` (0.5 pt) | Script uses `w:sz="6"` (0.75 pt) dashed `#999999` |
