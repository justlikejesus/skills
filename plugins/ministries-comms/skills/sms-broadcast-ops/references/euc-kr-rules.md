# EUC-KR Encoding & Korean SMS Byte-Budget Rules

## Contents

- Byte Calculation Rules
- Unsafe Symbol Replacement Table (Verified Against KS X 1001)
- Safe 2-Byte Symbols vs 1-Byte ASCII Alternatives
- 90-Byte SMS Compression Checklist
- Reusable Ministry SMS / LMS Copy Templates

---

## Byte Calculation Rules

Aligo encodes SMS/LMS in **EUC-KR (KS X 1001 + Hangul syllables)**:

| Character Class | Byte Cost | Examples |
| --- | --- | --- |
| Printable ASCII (`0x20–0x7E`), `\n`, `\r`, `\t` | **1 byte** | `a-z`, `A-Z`, `0-9`, `[ ]`, `-`, `*`, `:`, `/`, `~`, space, newline |
| Korean Hangul syllables (`가–힣`) | **2 bytes** | Every syllable = 2B (`안녕하세요` = 10B) |
| KS X 1001 2-byte symbols & Hanja | **2 bytes** | `☆`, `★`, `▶`, `→`, `·`, `※`, `【`, `】`, `…`, `☎`, `①` |
| Non-EUC-KR Unicode (emoji, extended symbols) | **CORRUPTED (`?`)** | Arrives as `?` on recipient phones — **must remove/replace** |

- **SMS cap**: `<= 90` bytes (8.4원/건). Even 91 bytes silently upgrades to LMS (25원/건, ~3× cost).
- **LMS cap**: `91–2,000` bytes (25원/건); optional `msgTitle` `<= 44` bytes (~22 Hangul chars).
- **Always trust `preview-sms-send` `byteLength` and `eucKrSafe`** as ground truth rather than mental math.

---

## Unsafe Symbol Replacement Table (Verified Against KS X 1001)

Every symbol in the left column fails strict `euc-kr` decoding and reaches Korean handsets as `?`. Replace with the safe equivalent:

| Unsafe Character | Unicode | Safe LMS Replacement (2B) | Byte-Saving SMS Replacement (1B ASCII) |
| --- | --- | --- | --- |
| `•` (bullet) | `U+2022` | `·` (`U+00B7`) or `■` | `-` or `*` |
| `—` (em-dash) | `U+2014` | `-` or `~` | `-` or `~` |
| `–` (en-dash) | `U+2013` | `-` or `~` | `-` or `~` |
| `▸` (small triangle) | `U+25B8` | `▶` (`U+25B6`) | `>` |
| `➜` / `➔` (heavy arrow) | `U+279C` / `U+2794` | `→` (`U+2192`) | `->` |
| `✓` / `✔` (checkmark) | `U+2713` / `U+2714` | `※` or `■` | `[V]` or `-` |
| `✝` / `✝️` (cross) | `U+271D` | (remove or use `[JLJ]`) | (remove) |
| `❤️` (red heart w/ VS16) | `U+2764+FE0F` | `♥` (`U+2665`) or `♡` | (remove) |
| `🩸` (drop of blood) | `U+1FA78` | (remove; spell out `보혈`) | (remove) |
| `🙏` (folded hands) | `U+1F64F` | (remove; use warm Korean) | (remove) |
| `✨` / `🌟` (sparkles/star) | `U+2728` / `U+1F31F` | `★` or `☆` | `*` |
| `📌` / `📣` / `📢` (pin/announce) | `U+1F4CC` / `U+1F4E3` | `※` or `▶` | `[안내]` |
| `✅` / `☑️` (green check) | `U+2705` | `■` or `▶` | `-` |
| `🔥` (fire) | `U+1F525` | `★` or (remove) | (remove) |
| `📅` / `🕒` / `📍` / `🔗` / `✈️` | Emoji block | `■` / `▶` / plain labels (`일시:`, `장소:`) | `일시:` / `장소:` / bare URL |
| Non-breaking space / ZWSP | `U+00A0` / `U+200B` | Regular ASCII space (`0x20`) | Regular ASCII space (`0x20`) |

---

## Safe 2-Byte Symbols vs 1-Byte ASCII Alternatives

These symbols **ARE EUC-KR safe**, but each consumes **2 bytes** (plus surrounding spaces). In LMS they add clean visual hierarchy; in tight ≤ 90B SMS swap them to 1-byte ASCII:

| Safe 2-Byte Symbol | LMS Usage | 1-Byte SMS Swap (Saves 1B each) |
| --- | --- | --- |
| `☆` / `★` | Section highlight or title accents | `*` or omit |
| `▶` / `▷` | Call-to-action / link lead-in (`▶ 신청하기`) | `>` or omit |
| `→` / `←` | Direction / sequence (`신청→입금`) | `->` or `/` |
| `·` (middle dot `U+00B7`) | Compact list separator (`일시·장소`) | `/` or `,` |
| `【` `】` / `「` `」` | Header bracket (`【안내】`) | `[` `]` (saves 2B per pair!) |
| `※` | Footnote / caution | `*` |
| `…` (ellipsis `U+2026`) | Soft pause | `...` (actually 3B; keep `…` if needed) |
| `“ ”` / `‘ ’` (curly quotes) | Safe in KS X 1001, 2B each | `"` / `'` (1B each, cleaner on all phones) |

---

## 90-Byte SMS Compression Checklist

When `preview-sms-send` reports 91–120 bytes and the user wants cheap 8.4원 SMS:

1. **Shorten every URL** via `create-short-url` (`https://t.jljm.org/xxx` = 22B; dropping `https://` to `t.jljm.org/xxx` saves 8B, though keep `https://` if clickable auto-link reliability on older Android phones is preferred — verify with user).
2. **Swap 2-byte brackets/symbols to 1-byte ASCII**: `【JLJ】` (9B) → `[JLJ]` (5B); `▶ ` (3B) → nothing or `>` (1B).
3. **Use compact KST dates**: `5/15(금) 19:30` (14B) instead of `5월 15일 금요일 오후 7시 30분` (34B).
4. **Drop filler greetings** in 90B mode: `[JLJ]` prefix replaces `안녕하세요, 저스트라이크지저스 미니스트리입니다.` (47B!).
5. **Re-run recipient-free `preview-sms-send`** after edits to confirm `byteLength <= 90` and `eucKrSafe === true`.

---

## Reusable Ministry SMS / LMS Copy Templates

### 1. Weekly Sermon / YouTube Blast (≤ 90B SMS)

```text
[JLJ] 이번 주 설교 말씀이 올라왔습니다.
은혜 나누세요!
https://t.jljm.org/(코드)
```

### 2. Gathering / Prayer Zoom Reminder (≤ 90B SMS)

```text
[JLJ] 오늘 밤 9:30 (모임명) Zoom 기도회!
입장링크:
https://t.jljm.org/(코드)
```

### 3. Detailed Event / Registration Announcement (LMS, `msgTitle` ≤ 44B)

- `msgTitle`: `[JLJ] (행사명) 신청 안내`

```text
안녕하세요, 저스트라이크지저스 미니스트리입니다.

(행사명) 안내드립니다.

■ 일시: (날짜/요일) (시간)
■ 장소: (장소 또는 Zoom)
■ 대상: (대상)

▶ 신청 및 자세히 보기
https://t.jljm.org/(코드)

※ 문의: (담당자/안내 연락처)
감사합니다.
```
