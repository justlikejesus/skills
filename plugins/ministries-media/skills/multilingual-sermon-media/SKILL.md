---
name: multilingual-sermon-media
description: Produces one-shot 9-language Christian ministry translations (EN, AR, ZH, JA, FR, PT, ES, RU, VI), timecode-safe .srt sermon subtitles, Korean phonetic dubbing guides, and question-hook Threads promotional copy. Use when translating Korean sermon titles, worship phrases, or YouTube metadata into multiple languages (9개 언어 번역, 다국어 유튜브 제목), translating or QC-ing .srt subtitle files (자막 번역), creating foreign-language pronunciation guides for voiceovers (발음 가이드, 더빙 대본), or drafting Threads posts from sermon transcripts (스레드 홍보 문구, 질문형 후킹 멘트).
---

# Multilingual Sermon Media & Ministry Copy

Standardized localization and social-copy production for Just Like Jesus Ministries across YouTube, Reels/Shorts, Threads, and global mission broadcasts.

## 1. Mode Selection

| User Request | Mode | Default Deliverable |
| --- | --- | --- |
| Sermon title, worship phrase, or short caption for global channels ("9개 언어로 번역", "다국어 제목") | **9-Language Table** | One-shot Markdown table covering all 9 fixed languages (`EN, AR, ZH, JA, FR, PT, ES, RU, VI`) in a single response |
| Uploaded `.srt` file or timestamped sermon script ("자막 번역", "SRT 번역/검수") | **Timecode-Safe `.srt`** | Translated `.srt` with 1:1 cue indices and untouched timestamps, verified via `python3 scripts/validate_srt.py` |
| Foreign-language greeting, prayer, or narration recorded by Korean staff ("발음 가이드", "더빙") | **Phonetic Dubbing Guide** | Phrase-by-phrase table: Target script · Korean meaning · Slow-readable Hangul phonetics with `/` breath pauses |
| Sermon transcript or link for Threads ("스레드 홍보 문구", "후킹 멘트 + 요약") | **Threads Hook Copy** | Question-hook opener (`질문형 후킹 멘트`) + **50자 요약** + **100자 요약** (2–3 variations) |

## 2. Mode A — One-Shot 9-Language Translation

**Fixed language set & order** (never ask language by language across multiple turns):

`EN` (English) → `AR` (Arabic) → `ZH` (Chinese Simplified `简体中文`) → `JA` (Japanese) → `FR` (French) → `PT` (Brazilian Portuguese) → `ES` (Spanish) → `RU` (Russian) → `VI` (Vietnamese).

- **Default to all 9 in one table** whenever the user asks for multilingual sermon titles, YouTube translations, or global captions. If the user explicitly names only 1–2 languages, output those cleanly and offer the remaining languages of the 9-language set in one brief line.
- **Natural church register**: Match authentic evangelical/Protestant scripture and worship phrasing in each language — never literal word-for-word machine translations. Consult [references/ministry-glossary.md](references/ministry-glossary.md) before translating theological terms (`보혈`, `기름부음`, `중보기도`, `축사`, `부흥`, `성령충만`, `제단`).
- **YouTube title limits**: Keep every translated title concise and punchy (`<= 90` chars, strictly `<= 100` YouTube limit) while preserving episode/part markers (`3-2편` → `Part 3-2` / localized equivalent).
- **Brand & speaker names**: Preserve `"Just Like Jesus Ministries"` (or localized equivalent when appropriate) and transliterate Korean speaker names consistently per target script.

## 3. Mode B — Timecode-Safe `.srt` Translation & QC

```
- [ ] 1. Inspect source .srt: count cues, detect language, identify key theological terms from references/ministry-glossary.md
- [ ] 2. Translate cue-by-cue preserving exact cue numbers and exact `HH:MM:SS,mmm --> HH:MM:SS,mmm` timestamps
- [ ] 3. Keep <= 2 lines per cue and natural phrase boundaries (avoid orphan words at line breaks)
- [ ] 4. Run `python3 scripts/validate_srt.py --source source.srt translated.srt` and resolve all errors
- [ ] 5. Spot-check theological consistency (Holy Spirit, grace, cross, scripture quotes) before delivering
```

Validation command (always run via `python3` before delivering any `.srt`):

```bash
python3 scripts/validate_srt.py --source source.srt translated.srt --lang en
```

Supported `--lang` presets auto-check comfortable subtitle line lengths (`en`, `es`, `fr`, `pt`, `vi`: 42 chars; `ru`, `ar`: 38 chars; `ko`, `ja`, `zh`: 20 chars). Fix any reported timestamp drift, cue-count mismatch, or empty cue before returning the file.

## 4. Mode C — Korean Phonetic Dubbing Guide

When Korean staff record foreign-language greetings, prayers, or video narration:

1. Break the script into short spoken breath units (5–9 words max per row).
2. Output a clean 3-column table: **Target Language** | **한국어 의미** | **한국어 발음 가이드**.
3. Mark natural pauses with `/`, highlight primary stressed syllables in **bold**, and add brief pronunciation notes only for non-Korean sounds (e.g., `F/V`, `TH`, French nasals, Spanish rolled `R`). See [references/formats.md](references/formats.md) for exact conventions.

## 5. Mode D — Threads Hook Copy (`질문형 후킹 멘트 + 요약`)

**Non-negotiable house rule**: **NEVER write a flat declarative summary for Threads.** Every Threads draft MUST follow this exact structure:

1. **질문형 후킹 멘트 (Question Hook)**: A single scroll-stopping question capturing the real spiritual tension or counterintuitive truth of the sermon (e.g., `"기도는 오래 하는데, 왜 마음의 평안은 자꾸 사라질까요?"`).
2. **50자 요약 버전**: Tight punchy takeaway (including spaces, ~45–55 Korean characters) paired right beneath the hook.
3. **100자 요약 버전**: Fuller reflective takeaway (including spaces, ~90–110 Korean characters) paired beneath the hook.

Provide 2–3 distinct angle options (공감 질문형 / 역설 질문형 / 성찰 질문형). Avoid generic church clichés, exaggerated clickbait, emoji clutter, and hashtag walls (0–2 minimal tags only if requested).

## 6. Pre-Delivery Verification Checklist

- **9-language tables**: All 9 codes (`EN, AR, ZH, JA, FR, PT, ES, RU, VI`) present in fixed order; Christian register verified (especially Arabic Christian terms vs Islamic formulas, Chinese Simplified Protestant terms).
- **`.srt` files**: `python3 scripts/validate_srt.py` exits `0` with exact cue-count and timestamp parity.
- **Dubbing guides**: Every sentence segmented into natural breath units with readable Hangul phonetics and stress cues.
- **Threads copy**: Opens with a genuine `질문형 후킹 멘트`; both 50-char and 100-char versions verified for character length and natural Korean cadence.

## 7. References (One Level Deep)

- **9-language Christian & JLJM theological glossary**: Read [references/ministry-glossary.md](references/ministry-glossary.md) whenever translating sermon titles, prayers, or `.srt` subtitles to keep theological terms accurate across all 9 languages.
- **Exact templates & QC thresholds** (9-language table, `.srt` reading speeds, phonetic conventions, Threads hook examples): Read [references/formats.md](references/formats.md) before formatting deliverables or checking edge cases.
