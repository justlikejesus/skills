---
name: zoom-prayer-attendance
description: Recurring Zoom prayer-group KST attendance tracking, nickname normalization, Excel attendance matrix generation, and consecutive-absentee follow-up via the JLJM Admin MCP. Use when auditing recurring Zoom prayer or small-group attendance, generating monthly/weekly attendance spreadsheets, identifying consecutive absentees, or looking up absentee phone numbers — including "줌 출석부", "기도회 출석 정리", "연속 결석자 찾아줘", "금촛대 기도회 출석", "줌 참여자 엑셀", or Zoom participant attendance reports.
---

# Recurring Zoom Prayer Attendance & Absentee Follow-Up

Aggregates multi-session recurring Zoom prayer attendance in **KST (`Asia/Seoul`)** in a single MCP call, filters out 0–1 minute ghost joins, normalizes messy Korean/English/device Zoom nicknames against the official roster, exports a clean Excel attendance matrix, and resolves consecutive absentee phone numbers in one batch lookup.

## Workflow

```
Zoom Attendance Progress:
- [ ] 1. Identify recurring Zoom meeting ID & target KST date range
- [ ] 2. Pull aggregated KST attendance in ONE call (batch-attendance)
- [ ] 3. Load official prayer roster & normalize Zoom nicknames
- [ ] 4. Build styled Excel attendance matrix (출석현황 / 미확인닉네임 / 연속결석자)
- [ ] 5. Batch-lookup consecutive absentee phone numbers (ONE search-contacts call)
- [ ] 6. (Optional) Draft & send warm follow-up SMS via sms-broadcast-ops
```

### Step 1: Identify Meeting & KST Date Range

- If the user gives a meeting name (e.g., `"금촛대 기도회"`, `"태국 선교 준비기도회"`) without an ID, call `list-zoom-meetings` to locate the exact `meetingId`.
- Confirm the exact KST date window (`from` and `to` as `YYYY-MM-DD`, e.g., the past 4 weeks or a full calendar month).

### Step 2: Single-Call Batch Attendance (`zoom-meeting-participants`)

NEVER loop through 20–80 past meeting instances one by one. Always call `zoom-meeting-participants` with **`action: "batch-attendance"`**:

```json
{
  "action": "batch-attendance",
  "meetingId": "12345678901",
  "from": "2026-04-01",
  "to": "2026-04-30",
  "minDurationMinutes": 5,
  "minParticipants": 2
}
```

- `minDurationMinutes: 5` (default) strips accidental 0–1 min ghost joins and brief test clicks.
- `minParticipants: 2` (default) drops solo host test opens with zero attendees.
- All returned session dates and join/leave timestamps are already grouped in **KST (`Asia/Seoul`)**.
- If a member disconnected and rejoined on the same KST date, sum their duration for that date and count as one attendance (`O`).

### Step 3: Normalize Nicknames Against the Official Roster

Obtain the official member list from the user's roster file, Form submissions (`get-form-responses`), or dedicated SMS contact book (`list-sms-contact-books`).

Read [references/nickname-normalization.md](references/nickname-normalization.md) for the full normalization order and edge cases. Key rules:
- Strip campus/church prefixes (`송파_`, `영등포-`, `[안산]`), ecclesiastical titles (`목사`, `전도사`, `집사`, `권사`, `장로`, `성도`), and device suffixes (`의 iPhone`, `의 Galaxy`).
- Split shared-device couple/family joins (`홍길동/김은혜`, `홍길동+김은혜`) so **both** members receive credit.
- **Never guess generic device names** (`iPhone`, `Galaxy S24`, `SM-S918N`, `iPad`, `User`) or ambiguous partial names — place them in the **`미확인닉네임`** sheet with their KST dates and durations so a group leader can confirm identity.

### Step 4: Build Styled KST Excel Attendance Matrix

Generate an `.xlsx` workbook with 3 clear tabs:

1. **`출석현황` (Main Matrix)**:
   - Columns: `No`, `성명`, `소속/조`, each valid KST session date (`MM/DD(요일)`), `출석횟수`, `전체횟수`, `출석률(%)`, `연속결석`, `비고`.
   - Cell values: `O` (present ≥ `minDurationMinutes`), `X` (absent), or `O(45분)` when duration detail is requested.
   - Row highlights: soft yellow (`#FFF2CC`) for **2 consecutive absences**, soft coral (`#FCE4D6`) for **3+ consecutive absences** (trailing from the most recent session).
2. **`연속결석자` (Absentee Follow-Up List)**:
   - Filtered list of members with `>= 2` consecutive recent absences (or user's threshold), sorted by streak descending, showing last attended KST date + matched phone number from Step 5.
3. **`미확인닉네임` (Unmatched Zoom Display Names)**:
   - Every Zoom display name that did not cleanly match a roster member, with dates attended and total minutes, so zero real participants are silently marked absent.

### Step 5: Single-Call Batch Absentee Phone Lookup (`search-contacts`)

When staff want phone numbers for absentees (to call, KakaoTalk, or SMS), NEVER call `search-contacts` one person at a time. Pass all absentee names in **ONE batch call**:

```json
{
  "queries": ["홍길동", "김은혜", "박소망"],
  "deduplicateByPhone": true
}
```

- If a name returns **multiple distinct phone numbers (`동명이인`)**, display all candidates with their contact book names/memos and ask staff to confirm — never auto-select one.
- If a name returns zero matches, mark `[연락처 미등록]` clearly.

### Step 6: Optional Follow-Up SMS Handoff

If the user asks to send a warm encouragement text to consecutive absentees, hand off to **`sms-broadcast-ops`** (`preview-sms-send` → explicit confirmation → `send-sms` with verified phone numbers only).

## Non-Negotiable Guardrails

- **Always use `batch-attendance`**: Do not burn dozens of sequential per-instance Zoom tool calls when a date range is requested.
- **Always use batch `search-contacts({ queries: [...] })`**: Never run 10–30 sequential single-name contact lookups.
- **Always use KST (`Asia/Seoul`) dates**: Evening prayer meetings (e.g., 21:30–23:30 KST) are `12:30–14:30 UTC` — never mix UTC and KST dates.
- **Never fabricate attendance for generic devices**: Unmatched `iPhone` / `Galaxy` entries MUST go to `미확인닉네임` for leader verification.

## Pre-Delivery Verification Checklist

- [ ] `zoom-meeting-participants({ action: "batch-attendance" })` used with ghost-join thresholds (`minDurationMinutes`, `minParticipants`) explicitly reported.
- [ ] All session dates verified in KST (`Asia/Seoul`) with zero solo host test opens included.
- [ ] Couple/shared-device joins (`A/B`) credited to both members; unresolved device names listed in `미확인닉네임`.
- [ ] Consecutive-absence streak calculated strictly from the **most recent** valid session backward.
- [ ] Absentee phone numbers resolved via batch `search-contacts({ queries, deduplicateByPhone: true })` with any `동명이인` flagged clearly.

## References

- **Zoom display-name normalization pipeline, Korean church nickname examples & ghost-join rules** — read [references/nickname-normalization.md](references/nickname-normalization.md) when matching noisy participant names against a roster.
