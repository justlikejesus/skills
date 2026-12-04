---
name: overseas-mission-ops
description: End-to-end overseas short-term mission trip operations for Just Like Jesus Ministries — 7-stage SOP checklist, 10 senior-friendly KakaoTalk notice/poll templates, bilingual mission application form cloning, weekly prep Zoom scheduling, and batch passport image cropping/renaming to 1600x1126 JPEG with manifest CSV. Use when planning, organizing, or running a short-term overseas mission trip (Philippines, Thailand, Ghana, Uganda, Malawi, etc.) — including "단기선교 준비", "선교 SOP", "선교 신청서 복제", "단톡방 공지", "여권 사진 정리", "여권 일괄 리사이즈", "선교 기도회 줌", or mission rooming/checklist ops.
---

# Overseas Mission Trip Operations (JLJM)

Reusable 7-stage playbook for Just Like Jesus Ministries overseas mission trips (Philippines, Thailand, Ghana, Uganda, Malawi, and future destinations). Replaces ad-hoc forms, manual KakaoTalk drafting, and error-prone batch passport photo edits with standardized MCP workflows, senior-friendly templates, and a deterministic Python passport processor.

## Workflow Navigator

Match the current stage of the mission trip:

| Stage | Goal | Primary Tools / Assets |
| --- | --- | --- |
| **1. 기획·신청서** | Clone bilingual mission form + country cover banner | `create-form({ cloneFromForm })`, `generate-image` / `edit-image` |
| **2. 모집·홍보** | Launch KakaoTalk group, welcome & registration notices, SMS blast | [references/kakaotalk-templates.md](references/kakaotalk-templates.md) (#1–#2), `sms-broadcast-ops` |
| **3. 접수·회비·여권** | Export responses/photos, match mission fee deposits, batch-process passports | `export-form-responses`, `match-form-deposits`, `scripts/process_passports.py` |
| **4. 주간 준비 기도회** | Schedule weekly Sun 21:30–23:30 KST Zoom + share short link | `create-zoom-meeting`, `create-short-url`, Template #6 |
| **5. 항공·보험·단체복·방배정** | Flight notice, T-shirt size poll, rooming & allergy survey | Templates #3, #7, #8 |
| **6. 출국 전 인쇄·공항 집결** | 8-up name tags, 1-page roster, rooming sign-in, final airport brief | `print-forms-and-nametags`, Template #9 |
| **7. 현지 운영·귀국 감사** | Daily field coordination & post-trip testimony/photo sharing | [references/mission-sop.md](references/mission-sop.md), Template #10 |

Read [references/mission-sop.md](references/mission-sop.md) when planning a full mission timeline or generating a country-specific SOP checklist.

## 1. Bilingual Mission Form Cloning (`create-form`)

Never rebuild a 15–25 question mission application form from scratch when a prior mission form exists.

1. Call `list-forms` to locate the most recent overseas mission form (e.g., previous Philippines/Thailand/Uganda application).
2. Call `create-form` with **`cloneFromForm`** (source numeric ID string or slug) plus target overrides:
   - `title`: **bilingual `{ ko, en }`** (e.g., `{ "ko": "2026 (국가) 단기선교 신청서", "en": "2026 (Country) Short-Term Mission Application" }`)
   - `slug`: clean readable slug (e.g., `mission-uganda-2027`)
   - `theme.coverImageUrl`: optional 2:1 country flag/event cover URL (from `generate-image` / `manage-brand-assets`)
   - `status`: defaults to `"published"` so `shortUrl` (`f.jljm.org/...`) works immediately
3. Inspect the cloned questions via `get-form` and verify these mission essentials are present (add via `update-form` only if missing):
   - 한글 이름, 여권 영문 성명 (Passport Full Name), 생년월일, 성별, 연락처 (`phoneFormat: "kr"`), 비상 연락처
   - 여권번호, 여권 만료일 (출국일 기준 **6개월 이상 잔여** 안내), 여권 사본 사진 업로드
   - 건강 상태 / 복용 약 / 음식 알레르기, 단체 티셔츠 사이즈, 해외 단기선교 경험, 희망 룸메이트
4. Shorten the live form URL via `create-short-url` if sharing by SMS (`t.jljm.org/...`).

## 2. Weekly Prep Zoom Scheduling (`create-zoom-meeting`)

Standard mission prep prayer meetings run **weekly on Sundays, 21:30–23:30 KST (120 min)**:

```json
{
  "topic": "(국가) 단기선교 준비 기도회",
  "startTime": "YYYY-MM-DDT21:30:00",
  "duration": 120,
  "timezone": "Asia/Seoul",
  "recurrenceType": "weekly",
  "weeklyDays": "1",
  "recurrenceEndDate": "YYYY-MM-DD",
  "createShortUrl": true,
  "shortUrlMedium": "kakaotalk",
  "addToCalendar": true
}
```

- Always verify the returned `joinUrl`, plaintext `password`, `shortUrl`, and assigned `hostEmail` (the MCP auto-checks recurring host availability so meetings never collide).
- To reschedule or rename later without breaking the shared link, use `update-zoom-meeting` — never delete and recreate unless unavoidable.

## 3. Senior-Friendly KakaoTalk Notices & Polls

Read [references/kakaotalk-templates.md](references/kakaotalk-templates.md) whenever drafting KakaoTalk group messages or polls. Rules:
- Keep every placeholder replaced cleanly (`(국가)`, `(기간)`, `(금액)`, `(날짜)`, `(링크)`) — **zero unreplaced parentheses** in final sent copy.
- Use short lines, clear bullet hierarchy, and warm respectful Korean suitable for senior saints.
- Never paste raw personal phone numbers, passport numbers, or resident registration numbers into group templates.

## 4. Batch Passport Cropping, Rotation & Renaming

Travel agencies and airlines require uniform horizontal passport bio-page JPEGs (`1600 × 1126`) with standardized Korean/English filenames.

1. Export uploaded passport images from the mission form using `export-form-responses({ formId, format: "photos_zip" })` (or receive a ZIP/folder from staff).
2. Prepare an optional UTF-8 CSV mapping file (`source_file,ko_name,en_name`) when filenames are generic phone IDs (`IMG_1234.JPG`).
3. Run the bundled deterministic script via `python3` (requires `Pillow`: `pip install pillow`):

```bash
python3 scripts/process_passports.py \
  --input passports_raw.zip \
  --output passports_ready/ \
  --mapping roster_map.csv \
  --verify
```

What `scripts/process_passports.py` guarantees:
- **EXIF auto-orient** (`ImageOps.exif_transpose`) fixes sideways iPhone/Android photos.
- **Landscape normalization** rotates portrait passport scans to horizontal orientation.
- **Smart border trim + safe fit to `1600 × 1126` JPEG** (never clips the bottom MRZ code or left passport photo).
- **NFC-normalized sanitized filenames**: `001_홍길동_HONG_GILDONG.jpg` (zero NFD macOS decomposition glitches, zero duplicate collisions).
- **Excel-safe UTF-8-BOM manifest (`passport_manifest.csv`)**: logs every source file, output file, rotation, dimensions, and flags low-resolution (`< 800 px`) or unreadable images for manual follow-up.

## Cross-Skill Handoffs

- **Mission fee deposit matching**: Use `form-deposit-and-roster-reconcile` (`match-form-deposits`) rather than matching bank transfers by eye.
- **SMS link blasts**: Use `sms-broadcast-ops` (can target `formId` applicants directly via `preview-sms-send` → `send-sms`).
- **Pre-departure name tags, rosters & rooming sheets**: Use `print-forms-and-nametags` (`nametags_8up`, `roster_1page`, `lodging_table`).

## Pre-Delivery Verification Checklist

- [ ] Cloned form has BOTH `ko` and `en` labels/options and `status: "published"`.
- [ ] Every KakaoTalk message has all `(국가)` / `(날짜)` / `(링크)` placeholders filled and zero unmasked sensitive PII.
- [ ] Zoom prep meeting uses `Asia/Seoul` KST, `weeklyDays: "1"` (Sunday), and verified non-colliding host.
- [ ] `scripts/process_passports.py --verify` exited `0`; `passport_manifest.csv` reviewed for any `LOW_RES` or `FAILED` rows (ask affected members to re-photograph clearly before ticketing!).
- [ ] Passport expiry dates verified **>= 6 months beyond return date** before booking flights.

## References

- **7-stage reusable `(국가)` mission SOP & field checklist** — read [references/mission-sop.md](references/mission-sop.md) when planning or tracking mission stages.
- **10 senior-friendly KakaoTalk notice & poll templates** — read [references/kakaotalk-templates.md](references/kakaotalk-templates.md) when drafting any group announcement or survey.
