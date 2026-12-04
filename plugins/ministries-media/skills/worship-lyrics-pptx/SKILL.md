---
name: worship-lyrics-pptx
description: Builds OpenOffice- and PowerPoint-compatible 16:9 worship lyrics and scripture PPTX decks for church projectors (black background) or bright TV screens (white background). Use when converting photographed hymn/CCM sheet music (찬양 악보 사진), worship setlists (찬양 콘티), prayer declarations (선포 기도), or Bible readings (성경 봉독) into Korean projection slides, reordering worship slides, or fixing invisible black-on-black text in OpenOffice Impress.
---

# Worship Lyrics & Scripture PPTX

Convert user-supplied worship sheet music photos, pasted lyrics, song order (`찬양 콘티`), and optional scripture passages into a clean 16:9 `.pptx` deck that renders reliably in **OpenOffice Impress**, **LibreOffice Impress**, **PowerPoint**, and **Keynote**.

## 1. Display Modes

| Mode | Flag | Background | Main Text | Accent / Reference | Text Position | Use Case |
| --- | --- | --- | --- | --- | --- | --- |
| Projector (default) | `--theme black` | `#000000` | `#FFFFFF` | `#D8B66A` | `top` | Sanctuary beam projector / livestream lower-safe projection |
| TV / Monitor | `--theme white` | `#FFFFFF` | `#111111` | `#6B5D4F` | `center` (or `top`) | Bright classroom TV / LED screen |

Default font: **Noto Sans KR** Bold (explicitly written to both `<a:latin>` and `<a:ea>` XML tags so Korean glyphs render cleanly across macOS, Windows, and OpenOffice).

## 2. Workflow

```
- [ ] 1. Collect inputs: sheet music photos or pasted text, exact song order (콘티), repeat flow, display mode (black/white), optional scripture
- [ ] 2. Transcribe verbatim from user-supplied materials; flag any blurry/illegible bars instead of guessing
- [ ] 3. Segment each song into 2-line slides along natural singing breaths; expand repeats (1절→후렴→2절→후렴→브릿지→후렴)
- [ ] 4. Write deck JSON spec and run python3 scripts/build_worship_pptx.py spec.json output.pptx
- [ ] 5. Confirm script verification passes (explicit srgbClr on every run + every slide bg) and report slide summary
```

## 3. Non-Negotiable Rules

1. **Always use the bundled builder script** — never hand-write ad-hoc `python-pptx` code that omits run-level colors. OpenOffice Impress ignores inherited theme colors and renders invisible **black-on-black text** unless every `<a:rPr>` run carries an explicit `<a:solidFill><a:srgbClr val="..."/></a:solidFill>` AND every slide carries an explicit `<p:bg><p:bgPr><a:solidFill><a:srgbClr val="..."/>`.
2. **Transcribe only user-provided lyrics**: Read exact text from the supplied sheet music photos or pasted lyrics for the congregation's local worship service. Never invent or guess unreadable lines — mark `[확인 필요: ...]` and ask the user to verify that bar.
3. **Follow musical roadmaps faithfully**: Trace repeat signs (`||: :||`), 1st/2nd endings (`1.` / `2.`), `D.S. al Coda`, `D.C. al Fine`, and user-requested verse/chorus order so the slide operator only presses Next (`→`) during live worship.
4. **Singing-friendly line breaks**: Maximum **2 lines per lyric slide** (3 short lines only when an indivisible phrase requires it). Never split a Korean word (`어절`) across lines or slides.
5. **Transition blanks**: Insert a blank blackout slide (`{"type": "blank"}`) between songs by default (`"insert_blank_between_songs": true`) so the operator has a clean visual pause between songs.

## 4. Building the Deck (JSON Spec + Script)

Create a UTF-8 JSON spec file (e.g., `worship_spec.json`):

```json
{
  "title": "주일 찬양 콘티",
  "theme": "black",
  "position": "top",
  "font": "Noto Sans KR",
  "insert_blank_between_songs": true,
  "items": [
    {
      "type": "song",
      "title": "주님을 찬양해",
      "subtitle": "G Key",
      "include_title_slide": true,
      "slides": [
        ["거룩하신 주님 앞에", "나의 마음을 드립니다"],
        ["찬양과 영광을", "주께 올려드립니다"]
      ]
    },
    {
      "type": "scripture",
      "reference": "요한복음 14장 12절",
      "lines": [
        "내가 진실로 진실로 너희에게 이르노니",
        "나를 믿는 자는 내가 하는 일을 그도 할 것이요"
      ]
    },
    {
      "type": "declaration",
      "header": "선포 기도",
      "lines": [
        "주님은 나의 목자시니",
        "내게 부족함이 없으리로다"
      ]
    }
  ]
}
```

Run the builder through `python3` (works both with `python-pptx` installed and zero-dependency pure-stdlib OOXML):

```bash
python3 scripts/build_worship_pptx.py worship_spec.json output.pptx
```

Optional CLI overrides:
- `--theme black|white` (overrides JSON `theme`)
- `--position top|center` (overrides JSON `position`)
- `--font "Noto Sans KR"` (overrides JSON `font`)
- `--backend auto|pptx|ooxml` (default `auto`: uses `python-pptx` if available, else pure-stdlib OOXML; both serialize identical explicit `<a:srgbClr>` fills)
- `--verify existing.pptx` (audits any `.pptx` for OpenOffice color safety without rebuilding)

The script automatically runs `--verify` after writing `output.pptx` and exits non-zero if any run lacks an explicit `<a:solidFill><a:srgbClr>` or matches its slide background color.

## 5. Pre-Delivery Verification Checklist

Before delivering the `.pptx` to the user:

1. `python3 scripts/build_worship_pptx.py` exited `0` and printed `VERIFY OK` with zero color-contrast errors.
2. Song order matches the user's stated `찬양 콘티` (including repeats, chorus returns, and bridge order).
3. Every lyric slide has 1–2 balanced lines with zero broken Korean words or typos from sheet-music OCR.
4. Scripture references and wording match the requested translation verbatim (zero hallucinated verse text).
5. Display theme (`black` projector vs `white` TV) and text position (`top` vs `center`) match the venue request.

Provide a brief slide-by-slide index (`1. [제목] ... / 2–9. 가사 / 10. [빈 슬라이드] ...`) so the worship operator can scan the flow at a glance.

## 6. Reference (One Level Deep)

- **Sheet-music transcription, line-breaking cadence, scripture pagination & OpenOffice XML rules**: Read [references/formatting-rules.md](references/formatting-rules.md) when working with complex multi-verse chord sheets, repeat roadmaps, long scripture passages, or troubleshooting OpenOffice display quirks.
