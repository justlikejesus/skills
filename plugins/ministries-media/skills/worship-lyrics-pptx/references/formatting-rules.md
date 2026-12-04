# Worship Lyrics PPTX Formatting & OpenOffice Compatibility Rules

Detailed transcription, slide-pacing, and OOXML serialization rules for church worship decks.

## Contents

- Sheet-Music OCR & Musical Roadmap Rules
- Lyric Line-Breaking & Slide Cadence
- Scripture & Prayer Declaration Slides
- Projector (Black) vs TV (White) Typography Specs
- Reordering & Updating Existing Decks
- Why OpenOffice Renders Black-on-Black (and How the Script Prevents It)

---

## Sheet-Music OCR & Musical Roadmap Rules

Photographed Korean CCM and hymn chord sheets frequently stack multiple verses under one melody line and use repeat marks. Trace the sheet systematically before building JSON:

1. **Multi-verse staves (`1.`, `2.`, `3.` stacked under notes)**: Read verse 1 completely from start to finish, then verse 2 completely — never interleave line 1 of verse 1 with line 1 of verse 2.
2. **Repeat marks (`||: ... :||`) and 1st/2nd endings (`1.` / `2.`)**: Expand the repeated section explicitly as duplicate slides in playback order so the projection operator only presses `→` (Next) during worship.
3. **D.C. / D.S. / Coda**:
   - `D.C. al Fine` → return to the beginning and stop at `Fine`.
   - `D.S. al Coda` → return to the Segno (`𝄋`), play to `To Coda`, then jump to `Coda (⊕)`.
4. **User-specified song order wins**: If the worship leader writes `"1절 → 후렴 → 2절 → 후렴 ×2 → 브릿지 → 후렴"`, follow that exact order even if the printed score shows a shorter structure.
5. **Chord symbols & dynamics**: Strip guitar chords (`G`, `D/F#`, `Em7`), tempo markings, and page numbers from lyric text. Keep musical key only in the song title slide's optional `subtitle` (e.g., `"G Key"`) if requested.
6. **Illegible or cropped measures**: Never guess missing Korean syllables. Put `[확인 필요]` in the draft summary and ask the user for the unclear line before finalizing.

## Lyric Line-Breaking & Slide Cadence

Congregations read slides from 10–30 meters away while singing. Optimize for instant glance recognition:

- **Lines per slide**: **2 lines** is the gold standard (1 line for short refrain climaxes or tag endings; 3 short lines only when splitting breaks a tight grammatical clause).
- **Characters per line**: Target **8–18 Korean characters** (including spaces) per line. Above ~22 characters, split at a natural singing breath or clause boundary.
- **Keep words intact**: Never split a Korean word (`어절`) across two lines or two slides.
- **Punctuation hygiene**: Omit trailing periods (`.`) and excessive commas at line ends; retain `?` and `!` only when they belong to the lyric's meaning.
- **Blank transition slides**: Place one blank slide (`{"type": "blank"}`) between consecutive songs (and optionally at the start/end of the deck) so the screen rests cleanly between songs.

## Scripture & Prayer Declaration Slides

- **Scripture slides (`"type": "scripture"`)**:
  - `reference`: Formatted clearly in Korean Protestant style (e.g., `"요한복음 14장 12절"` or `"로마서 4장 7-8절"`).
  - Paginate long passages across multiple slides (~2–4 lines or ~45–65 Korean characters per slide) so font size stays readable (`>= 36pt`) from the back row.
  - Keep verse wording 100% verbatim from the user's supplied text or requested Korean translation (개역개정 unless otherwise specified).
- **Prayer declarations (`"type": "declaration"`)**:
  - Use an optional short header (`"선포 기도"`, `"고백"`) in the accent color above 2–3 bold lines of congregational declaration text.

## Projector (Black) vs TV (White) Typography Specs

| Slide Type | Projector (`--theme black`) | TV (`--theme white`) | Font Size (16:9 `13.333"×7.5"`) |
| --- | --- | --- | --- |
| Song Title | `#FFFFFF` title + `#D8B66A` subtitle on `#000000` | `#111111` title + `#6B5D4F` subtitle on `#FFFFFF` | Title `56pt` Bold · Subtitle `28pt` |
| Lyrics (1–2 lines) | `#FFFFFF` on `#000000`, `top` zone (`y = 0.65"`) | `#111111` on `#FFFFFF`, `center` (or `top`) | `54pt` Bold (auto-scales down to `44pt`/`38pt` for long lines) |
| Scripture | `#D8B66A` ref + `#FFFFFF` body on `#000000` | `#6B5D4F` ref + `#111111` body on `#FFFFFF` | Ref `32pt` Bold · Body `40pt` Bold |
| Declaration | `#D8B66A` header + `#FFFFFF` body on `#000000` | `#6B5D4F` header + `#111111` body on `#FFFFFF` | Header `30pt` Bold · Body `46pt` Bold |
| Blank | Solid `#000000`, zero text shapes | Solid `#FFFFFF`, zero text shapes | — |

**Why `top` positioning on projectors?** Lower-third lyrics are blocked by standing congregants' heads and stage equipment; placing lyrics in the upper third (`top`) keeps every line unobstructed.

## Reordering & Updating Existing Decks

When the user asks to reorder songs, duplicate a chorus slide, or switch an existing black projector deck to a white TV deck:
- Update the JSON spec (or pass flat `"slides": [...]` entries directly to `build_worship_pptx.py`) and re-run with `--theme white` / `--position center`.
- Re-running the builder guarantees consistent margins, font sizes, and OpenOffice XML colors across every slide.

## Why OpenOffice Renders Black-on-Black (and How the Script Prevents It)

OpenOffice Impress diverges from PowerPoint in two ways that break naively generated decks:

1. **Inherited theme colors (`schemeClr` / missing `solidFill`)**: When text runs omit `<a:solidFill><a:srgbClr val="FFFFFF"/>` and rely on slide-master `tx1`, OpenOffice frequently resolves `tx1` to `#000000` even over a `#000000` background — producing invisible black text on black slides.
2. **Missing East Asian font face (`<a:ea>`)**: Setting only `<a:latin typeface="Noto Sans KR"/>` leaves Korean glyphs falling back to an arbitrary system serif or box glyphs on Windows/Linux OpenOffice.

`scripts/build_worship_pptx.py` eliminates both defects deterministically:
- Writes `<p:bg><p:bgPr><a:solidFill><a:srgbClr val="..."/></a:solidFill><a:effectLst/></p:bgPr></p:bg>` directly on **every** slide XML.
- Writes `<a:solidFill><a:srgbClr val="..."/></a:solidFill>` AND `<a:latin>`, `<a:ea>`, `<a:cs>` typeface nodes on **every** `<a:rPr>`, `<a:defRPr>`, and `<a:endParaRPr>`.
- Runs `verify_pptx()` automatically after generation, failing non-zero if any run lacks an explicit `srgbClr` or has identical foreground and background colors.
