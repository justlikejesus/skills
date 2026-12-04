# Zoom Display-Name Normalization & Ghost-Join Rules

## Contents

- Ghost-Join & Session Filtering Rules
- 7-Step Nickname Normalization Pipeline
- Korean Church Zoom Nickname Edge-Case Table
- Shared-Device & Couple Join Rules
- Unmatched Nickname Triage

---

## Ghost-Join & Session Filtering Rules

Recurring Zoom prayer rooms frequently contain accidental opens and brief connection drops:

| Condition | Default Rule | Why |
| --- | --- | --- |
| Solo session (`participants < 2`) | Exclude (`minParticipants: 2`) | Filters host test-opens and accidental link clicks |
| Brief ghost join (`duration < 5 min`) | Exclude (`minDurationMinutes: 5`) | Filters wrong-room clicks and instant disconnects |
| Multiple joins on the same KST date | Sum durations per person per KST date | Seniors on mobile Wi-Fi often drop and rejoin 2–3 times; sum must meet `minDurationMinutes` to count as `O` |
| Host / co-host account (`jljm@...`) | Match to staff roster or label `[호스트]` | Prevent counting a shared ministry Zoom host license as an unknown absentee/unmatched user |
| Timezone grouping | Always **KST (`Asia/Seoul`, UTC+9)** | Late-night prayer meetings crossing midnight KST vs UTC will shift dates if UTC is used |

---

## 7-Step Nickname Normalization Pipeline

Apply these transformations in order when mapping raw Zoom `name` strings to the official member roster:

1. **Unicode NFC & trim**: Normalize Hangul to NFC (`unicodedata.normalize("NFC", s)`), strip leading/trailing spaces, emojis, and zero-width chars.
2. **Split shared/couple joins first**: If the string contains `/`, `&`, `+`, `,`, or `·` joining two human names (e.g., `홍길동/김은혜`, `박철수,이영희`), split into individual candidate tokens before further cleaning.
3. **Strip device suffixes/prefixes**:
   - Korean possessive device tags: `의 iPhone`, `의 아이폰`, `의 Galaxy`, `의 갤럭시`, `의 iPad`, `'s iPhone`, `'s iPad`, `'s Galaxy` → keep the owner name prefix (`박소망의 iPhone` → `박소망`).
   - Pure device defaults (`iPhone`, `iPad`, `Galaxy S24`, `SM-S918N`, `SM-A536N`, `DESKTOP-...`, `Android`, `User`, `Zoom 사용자`) → classify immediately as **`UNMATCHED_DEVICE`** (do not try to match!).
4. **Strip parenthetical & bracket metadata**: Remove `(송파)`, `[영등포]`, `(1조)`, `(안산캠퍼스)` while optionally preserving the region/campus tag as a tie-breaker for `동명이인`!
5. **Strip campus/region/team prefixes & separators**: Remove leading/trailing campus tags (`송파_`, `영등포-`, `안산 `, `1조 `, `청년부 `) when followed by a 2–4 character Korean name.
6. **Strip ecclesiastical & honorific titles**: Remove trailing or leading `목사님`, `목사`, `사모님`, `사모`, `전도사님`, `전도사`, `장로님`, `장로`, `권사님`, `권사`, `안수집사`, `집사님`, `집사`, `성도님`, `성도`, `형제`, `자매`, `님`.
7. **Match against roster**:
   - Exact Korean full-name match (using stripped campus tag to disambiguate `동명이인` if two roster members share a name).
   - If ASCII/Romanized (e.g., `Hong Gildong`, `Gildong Hong`, `Eunhye Kim`), check against roster English name column or standard Korean Romanization match (case-insensitive, order-agnostic surname/given name).
   - If phone digits appear (`010-1234-5678` or last 4 digits `5678`), match against roster phone column.
   - Anything still unmatched or ambiguous → route to **`미확인닉네임`** sheet!

---

## Korean Church Zoom Nickname Edge-Case Table

| Raw Zoom Display Name | Normalized Result | Match Status |
| --- | --- | --- |
| `송파_홍길동 집사` | `홍길동` (hint: `송파`) | Auto-match (uses `송파` if 동명이인) |
| `김은혜 권사님(영등포)` | `김은혜` (hint: `영등포`) | Auto-match |
| `박소망의 iPhone` | `박소망` | Auto-match |
| `Hong Gildong` | `홍길동` (via English roster col) | Auto-match if unambiguous |
| `홍길동/김은혜` | `홍길동` + `김은혜` | Credit BOTH members |
| `홍길동 가정` | `홍길동` (+ flag household) | Credit `홍길동`, note family members for leader check |
| `길동` (given name only) | Ambiguous | Route to `미확인닉네임` unless uniquely matches 1 roster member (still note `[부분일치 확인]`) |
| `iPhone` / `SM-S918N` / `Galaxy Tab` | `UNMATCHED_DEVICE` | Route to `미확인닉네임` (never guess!) |
| `010-0000-1234` | Phone lookup | Auto-match if phone is in roster |

---

## Shared-Device & Couple Join Rules

- **Explicit dual names (`홍길동/김은혜`, `홍길동·김은혜`, `홍길동+김은혜`)**: Credit both individuals for the session duration.
- **Known spouse/family pairs** (if the user supplies a shared-device mapping, e.g. `홍길동 Zoom = 홍길동 + 김은혜`): Apply consistently across the whole period and document the mapping rule in the `비고` column.
- **Never assume a spouse attended** just because one partner joined, unless explicitly confirmed by the user or indicated in the display name.

---

## Unmatched Nickname Triage

Every row in the **`미확인닉네임`** tab should include:

| Column | Purpose |
| --- | --- |
| `원본 줌 닉네임` | Exact display string from Zoom |
| `참석 날짜(KST)` | Comma-separated KST dates attended (e.g., `04/05, 04/12`) |
| `총 체류시간(분)` | Sum of valid minutes across sessions |
| `추정 사유` | `기기명 기본값` / `명단 미등록` / `동명이인 확인필요` / `부분이름` |
| `확인된 성명 (담당자 기입)` | Blank cell for leader to fill in for future runs |
