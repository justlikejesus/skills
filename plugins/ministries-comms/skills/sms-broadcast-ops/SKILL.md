---
name: sms-broadcast-ops
description: Weekly bulk and targeted Korean SMS, LMS, and MMS campaign operations for Just Like Jesus Ministries via the JLJM Admin MCP (Aligo SMS, t.jljm.org short URLs, contact books, KST scheduling, delivery checks, and blocked-number hygiene). Use when drafting, shortening, validating, previewing, scheduling, sending, or checking Korean church text blasts — including "전체문자", "문자 보내줘", "90바이트 맞춰줘", "단축링크 만들어서 문자", "예약문자", "수신거부 확인", "발송 결과", YouTube/Zoom/Form link announcements, or SMS/LMS/MMS blasts.
---

# SMS Broadcast Operations (JLJM Admin MCP)

Operational playbook for weekly and ad-hoc Korean SMS/LMS/MMS campaigns on the JLJM Admin MCP (`mcp.justlikejesus.life`). Prevents broken EUC-KR `?` characters, stale Zoom/Form links, `"전체문자"` target mistakes, accidental immediate blasts, and `"전송중"` false-failure panic.

## Pricing & Message Types (Aligo)

| Type | Limit | Unit Cost | Notes |
| --- | --- | --- | --- |
| **SMS** | ≤ 90 bytes (~45 Hangul chars) | 8.4원/건 | Default target for weekly broadcasts with a `t.jljm.org` link |
| **LMS** | 91–2,000 bytes | 25원/건 | Optional `msgTitle` (≤ 44 bytes) displays bold at top |
| **MMS** | ≤ 2,000 bytes + HTTPS `imageUrl` (≤ 1MB JPG/PNG/GIF) | 60원/건 | Use when poster/flyer image is explicitly requested |

## Workflow

Copy and track every step on real campaigns:

```
SMS Broadcast Progress:
- [ ] 1. Resolve & verify destination link (t.jljm.org)
- [ ] 2. Draft & validate EUC-KR copy (recipient-free preview-sms-send)
- [ ] 3. Disambiguate recipients ("전체문자", book IDs, Form ID, exclusions)
- [ ] 4. Confirm KST schedule (immediate vs rdate/rtime ≥ 10 min ahead)
- [ ] 5. Run full preview-sms-send (credits + blockedRecipients + previewToken)
- [ ] 6. Obtain explicit user confirmation, then call send-sms
- [ ] 7. Post-send verification & opt-out / failure cleanup
```

### Step 1: Resolve & Verify Links (`t.jljm.org`)

- **Never paste stale links from memory.** If the user mentions a recurring Zoom meeting, form, or ongoing series, check existing records first (`list-short-urls`, `list-forms`, `list-zoom-meetings`).
- **New link**: call `create-short-url` (`medium: "sms"` is the default; YouTube `?si=` / `feature=share` tracking params are auto-deduplicated).
- **Reusable link** (weekly study guide, recurring Zoom link): find the existing entry via `list-short-urls({ search })` and update its target in place with `manage-short-urls({ shortenedUrlId, destinationUrl })` instead of minting throwaway short codes.

### Step 2: Draft & Validate Copy (Recipient-Free)

- Call `preview-sms-send` with **`message` ONLY** (omit `contactBookIds`, `phoneNumbers`, `allContactBooks`, and `formId`). This runs lightweight validation (`mode: "validate"`) with zero DB/Aligo calls and returns exact `byteLength`, `msgType`, `remainingBytes`, `eucKrSafe`, and `unsafeChars`.
- **When targeting 90B SMS**: iterate copy until `byteLength <= 90` and `eucKrSafe === true`. If copy must exceed 90B, present both a crisp **≤ 90B SMS draft** and a full **LMS draft** so the user chooses cost vs detail.
- **EUC-KR safety**: NEVER send emoji (`🙏✨📌✅🩸🔥`), `•`, `—`, `–`, `✓`, `✝`, or non-KS X 1001 arrows — Aligo delivers them as `?`. For the verified replacement table and byte-saving tricks, read [references/euc-kr-rules.md](references/euc-kr-rules.md).

### Step 3: Disambiguate Recipients

Always call `list-sms-contact-books` before picking books by name. Never guess numeric IDs.

| User request | Action |
| --- | --- |
| **`"전체문자"` / `"전체 발송"`** | **MUST disambiguate before sending.** State both options with counts from `list-sms-contact-books`: (A) `allContactBooks: true` — **모든 활성 주소록 전체** (전화번호 자동 중복 제거), vs (B) specific book such as `기본/전체` (`contactBookIds: [id]`). Wait for choice unless the user already specified `"모든 주소록"` or named a single book. |
| **Named group / class / mission team** | Match exact book ID from `list-sms-contact-books`, or pass `formId` (+ optional `formAnswerFilter: { questionKey, equals / contains }`) to target a Form's applicants directly without an Excel export. |
| **Ad-hoc phone list** | Pass `phoneNumbers: [{ phone, name? }]`. |
| **Exclusions** | Pass `excludePhones: [...]` for specific people to omit from a book or broadcast. |

### Step 4: Confirm KST Schedule

- All scheduling uses **KST (`Asia/Seoul`)**: `rdate` (`YYYYMMDD`) and `rtime` (`HHMM`), paired together and at least **10 minutes in the future**.
- **Check current KST time** (`get-context` if unsure) before filling `rdate`/`rtime` so you never submit a past or sub-10-minute schedule.
- If the user says `"내일 오전 9시"` or `"금요일 저녁 7시"`, echo the exact resolved KST date, weekday, and time (`2026-05-15 (금) 19:00 KST`, `rdate: "20260515"`, `rtime: "1900"`).
- **Never convert a requested scheduled send into an immediate send** (or omit `rdate`/`rtime`) to bypass a validation error — fix the date/time and re-preview instead.

### Step 5: Full Pre-Flight Preview (`preview-sms-send`)

Call `preview-sms-send` with the exact final `message`, `msgTitle`/`imageUrl` (if any), recipient selector, `excludePhones` (if any), and `rdate`/`rtime` (if scheduled).

Present ALL of the following in plain text (do not rely on rich widgets — mobile clients may not render them):

1. **FULL message text** inside a fenced code block (plus `msgTitle` and `imageUrl` if set).
2. **Type & bytes**: `SMS / LMS / MMS`, exact `byteLength` / limit, EUC-KR status (`안전` or exact `unsafeChars`).
3. **Target & breakdown**: book/form name(s), raw count → duplicates removed, blocked removed, international removed, manually excluded → **final send count**.
   - If `blockedRemoved > 0` and the user asks who was blocked, read `blockedRecipients` directly from the preview response (or call `manage-blocked-numbers({ action: "check", checkPhones: [...] })`). Never binary-search blocked numbers via repeated previews.
4. **Schedule**: `즉시 발송` OR exact `YYYY-MM-DD (요일) HH:MM KST`.
5. **Cost & Aligo balance**: unit cost × final count = estimated KRW vs remaining Aligo credits.
   - If `insufficientCredits` is true (or `check-sms-credits` shows insufficient balance), **STOP immediately** and report the shortfall + recharge link (`https://smartsms.aligo.in`). Do not call `send-sms`.

Then ask explicitly: **"위 내용으로 발송(또는 예약)하시겠습니까?"**

### Step 6: Execute `send-sms`

- Call `send-sms` **ONLY AFTER** explicit user confirmation (`"네"`, `"보내주세요"`, `"발송해줘"`).
- Pass the **exact same parameters** used in Step 5 plus the signed `previewToken` (valid 15 min) and a descriptive internal `title` (e.g., `2026-05-15 금요철야 안내`).
- If the user changes even 1 character, recipient, or schedule minute after preview, **re-run `preview-sms-send`** for a fresh `previewToken` and re-confirm.
- If a scheduled send must be cancelled or changed later, use `list-scheduled-sms` → `cancel-scheduled-sms`.

### Step 7: Post-Send Results & Hygiene

- **Delivery check**: call `get-sms-campaign-results({ action: "summary", campaignId })` first; use `action: "detail"` (+ `includeFailedSample: true` when investigating bad numbers) for carrier-level breakdown.
  - **`"전송중"` / `"발송중"` / `"대기"` / `"예약"` are `pending` (in-transit), NOT failures.** Never alarm staff by counting in-flight deliveries as failed — advise re-checking in 5–10 minutes.
- **Opt-out & blocked numbers**: use `manage-blocked-numbers`:
  - `action: "list"` supports `search`, `limit`, `offset`, and reports true `totalCount`.
  - `action: "check"` with `checkPhones: [...]` checks up to 100 numbers in one call.
  - `action: "add"` / `"remove"` updates opt-out numbers immediately.
- **Repeat failures**: after confirming with the user, archive chronically unreachable numbers (`없는번호`, `수신정지`, `수신거부`) using `manage-sms-contacts({ action: "archive_failed", dryRun: true })` first, then `dryRun: false` only on approval.

## Non-Negotiable Guardrails

| Risk | Rule |
| --- | --- |
| **Accidental mass send** | NEVER call `send-sms` without a fresh `preview-sms-send` and explicit user confirmation in the immediately preceding turn. |
| **`"전체문자"` ambiguity** | ALWAYS distinguish `allContactBooks: true` vs a single named book (`default`/etc.) with exact counts before calling `send-sms`. |
| **EUC-KR `?` corruption** | NEVER proceed when `eucKrSafe === false` unless every unsafe character is replaced and re-validated. |
| **Zero credits** | NEVER dispatch when `insufficientCredits === true`. |
| **Stale links** | ALWAYS verify Zoom/Form/YouTube URLs or existing `t.jljm.org` targets rather than guessing from memory. |
| **Duplicate retry** | NEVER re-call `send-sms` blindly after a timeout — check `list-sms-campaigns` first to avoid double-sending. |

## References

- **EUC-KR safe/unsafe symbol table, byte-saving swaps & copy templates** — read [references/euc-kr-rules.md](references/euc-kr-rules.md) when sanitizing emojis/symbols or trimming copy to fit ≤ 90 bytes.
