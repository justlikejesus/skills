# Output Formats & Quality Rules

Exact output templates and verification limits for 9-language tables, `.srt` subtitles, Korean phonetic dubbing guides, and Threads promotional copy.

## Contents

- 1. One-Shot 9-Language Translation Table
- 2. Timecode-Safe `.srt` Subtitle Standards
- 3. Korean Phonetic Dubbing Guide Conventions
- 4. Threads Question-Hook Copy Templates

---

## 1. One-Shot 9-Language Translation Table

Always output all 9 fixed languages in this exact order unless the user restricts the target list:

```markdown
### 원문: "[한국어 원문 제목/문구]"

| 코드 | 언어 | 번역 |
| --- | --- | --- |
| EN | 영어 | ... |
| AR | 아랍어 | ... |
| ZH | 중국어(간체) | ... |
| JA | 일본어 | ... |
| FR | 프랑스어 | ... |
| PT | 포르투갈어(BR) | ... |
| ES | 스페인어 | ... |
| RU | 러시아어 | ... |
| VI | 베트남어 | ... |
```

**Batching multiple titles**: If the user pastes 3+ sermon titles in one prompt, output one clean 9-language table per title (numbered `1.`, `2.`, `3.`) in the same single turn — never stop after 1 language to ask "next?".

**YouTube title hygiene**:
- Stay `<= 90` characters per language (YouTube hard limit: 100 chars).
- Keep episode/part numbers parallel (`축복의 원리 3-2편` → `Principles of Blessing (Part 3-2)`).
- Avoid ALL-CAPS shouting in languages with case distinction; use natural title or sentence case.

---

## 2. Timecode-Safe `.srt` Subtitle Standards

**Immutable structural invariants** (enforced by `scripts/validate_srt.py`):
1. Cue index count matches source `.srt` 1:1 (`1, 2, 3, ...`).
2. Every `HH:MM:SS,mmm --> HH:MM:SS,mmm` timestamp is copied byte-for-byte from the source `.srt` (unless the user explicitly asked to re-time/segment raw text).
3. Zero empty cues; UTF-8 encoding without broken surrogate characters; blank line between every cue block.

**Readability guidelines**:
- Max **2 lines per cue** (split balanced halves at natural clause boundaries — never leave a lone preposition/article/particle dangling at the end of line 1).
- Recommended max characters per line by language:
  - `EN, ES, FR, PT, VI`: `<= 42` chars/line
  - `RU, AR`: `<= 38` chars/line
  - `KO, JA, ZH`: `<= 18–20` chars/line
- Target reading speed: `<= 20` characters/second (CPS) for Latin scripts, `<= 12` CPS for Korean/Japanese/Chinese. Tighten filler words (`그냥`, `이제`, `어...`, `you know`) while keeping full theological meaning intact.
- Two speakers in one cue: prefix each line with `- ` (`- 안녕하세요` / `- 반갑습니다`).
- Quoted scripture: match standard Bible translations in the target language when recognizable (e.g., NIV/ESV for EN, 和合本 for ZH, Reina-Valera for ES) rather than back-translating loosely.

---

## 3. Korean Phonetic Dubbing Guide Conventions

Use when Korean speakers or ministry media staff record foreign-language greetings, invitations, or video voiceovers:

```markdown
| # | 원문 (Target) | 한국어 의미 | 한국어 발음 가이드 (천천히 읽기) |
| --- | --- | --- | --- |
| 1 | Welcome to Just Like Jesus Ministries! | 져스트라이크지저스 선교회에 오신 것을 환영합니다! | **웰**컴 투 / 저스트 **라**익 **지**저스 / **미**니스트리즈! |
| 2 | God bless you richly. | 하나님의 풍성한 축복이 함께하시길 바랍니다. | 갓 **블**레스 유 / **리**츨리. |
```

**Phonetic notation rules**:
- `/` marks a short natural breathing pause (~0.3s); `//` marks a full sentence pause.
- **Bold** marks primary word/phrase stress so Korean readers avoid flat syllable-timed delivery.
- Add a short `발음 팁` footer (2–3 bullets max) only for sounds absent in Korean (`F/V` lip bite, `TH` tongue between teeth, `R` vs `L`, French nasal endings, Portuguese `-ção` → `싸웅`).

---

## 4. Threads Question-Hook Copy Templates

**Mandatory pattern**: Every Threads post begins with a **`질문형 후킹 멘트`**, followed by concise body copy — never a dry summary like `"오늘 설교는 축복의 원리에 대해 나누었습니다."`

```markdown
### 옵션 1 — 공감 질문형
**후킹 질문:** [일상/신앙의 갈등을 건드리는 1문장 질문]

- **50자 버전 (약 50자):**
  [후킹 질문 + 핵심 한 줄 통찰]

- **100자 버전 (약 100자):**
  [후킹 질문]
  [핵심 메시지 1~2문장 + 묵상/시청 여운]
```

**Good vs Weak Hook Contrast**:
- ❌ Weak (flat summary): `"하나님의 축복은 순종에서 시작된다는 말씀입니다."`
- ✅ Strong (question hook): `"열심히 기도하는데도, 왜 같은 자리에서 계속 맴도는 느낌이 들까요?"`
- ❌ Weak (clickbait): `"이것만 알면 축복이 쏟아집니다!!🔥🙏"`
- ✅ Strong (reflective tension): `"축복을 구하는 기도와 하나님을 구하는 기도는 어디서 갈라질까요?"`

**House tone checks**:
- Warm, sincere, thoughtful Korean (`~요` conversational Threads tone).
- Count spaces when targeting 50자 (`45–55자`) and 100자 (`90–110자`) so staff can paste directly without trimming.
- Zero emoji spam and zero hashtag walls (omit hashtags by default; at most 1–2 subtle tags if the user asks).
