# Overseas Mission Trip 7-Stage SOP (`(국가)` Reusable Playbook)

## Contents

- Mission Timeline Overview
- Stage 1: Planning, Budget & Bilingual Form Cloning
- Stage 2: Recruitment, KakaoTalk Group & Promotion
- Stage 3: Registration, Fee Deposits & Passport Collection
- Stage 4: Weekly Prep Zoom & Team Training
- Stage 5: Flights, Travel Insurance, Group T-Shirts & Rooming
- Stage 6: Pre-Departure Printouts, Name Tags & Airport Brief
- Stage 7: On-Field Daily Ops & Post-Trip Debrief
- Standard Mission Application Fields

---

## Mission Timeline Overview

Replace `(국가)` with the target country (e.g., 필리핀, 태국, 가나, 우간다, 말라위) and adjust lead times for long-haul vs regional trips:

| Stage | Typical Timing | Key Deliverable |
| --- | --- | --- |
| 1. Planning & Form | D-90 ~ D-60 | Schedule, budget estimate, published bilingual form |
| 2. Recruitment & Promo | D-60 ~ D-45 | Poster/banner, SMS blast, KakaoTalk group opened |
| 3. Registration & Passports | D-45 ~ D-30 | Verified fee list, `1600×1126` passport ZIP + manifest |
| 4. Weekly Prep Zoom | D-45 ~ D-3 | Weekly Sun 21:30–23:30 KST prayer & training |
| 5. Flights, Insurance, Goods | D-30 ~ D-14 | E-tickets, travel insurance, T-shirts, rooming list |
| 6. Pre-Departure Printouts | D-10 ~ D-2 | 8-up name tags, 1-page roster, airport final notice |
| 7. Field Ops & Debrief | D-0 ~ D+7 | Daily ministry check-ins, testimony & photo archive |

---

## Stage 1: Planning, Budget & Bilingual Form Cloning

- [ ] Confirm mission dates, local host church/contact, visa or eTA/yellow-fever requirements, and per-person fee (`(금액)`).
- [ ] Create 2:1 country cover banner (via `ministries-images` / `generate-image`) and upload/link it on the form.
- [ ] Clone the previous overseas mission form via `create-form({ cloneFromForm })` with bilingual `{ ko, en }` title, description, and thank-you message.
- [ ] Double-check required fields (see *Standard Mission Application Fields* below), especially **health/allergies** and **passport expiry >= 6 months**.
- [ ] Mint a clean `t.jljm.org` short URL via `create-short-url` for SMS and KakaoTalk distribution.

## Stage 2: Recruitment, KakaoTalk Group & Promotion

- [ ] Open the `(국가) 단기선교` KakaoTalk group chat and pin KakaoTalk Template #1 (환영 인사) and #2 (신청서 안내).
- [ ] Send recruitment SMS/LMS blast using `sms-broadcast-ops` with the `t.jljm.org` registration link.
- [ ] Sync applicants periodically into a dedicated SMS contact book via `manage-sms-contacts({ action: "sync_from_form" })` or target `formId` directly.

## Stage 3: Registration, Fee Deposits & Passport Collection

- [ ] Reconcile bank deposits against form submissions using `form-deposit-and-roster-reconcile` (`match-form-deposits`) and follow up unpaid entries gently.
- [ ] Export submitted passport photos via `export-form-responses({ formId, format: "photos_zip" })`.
- [ ] Run `python3 scripts/process_passports.py --input ... --output ... --verify` to produce clean `1600×1126` horizontal JPEGs and `passport_manifest.csv`.
- [ ] Check every member's passport expiry (**must be >= 6 months after return date**) and exact English spelling against flight booking list.
- [ ] Contact any member flagged `LOW_RES` or blurry in `passport_manifest.csv` to retake a flat, glare-free photo.

## Stage 4: Weekly Prep Zoom & Team Training

- [ ] Schedule recurring Sunday `21:30–23:30 KST` prep prayer meetings via `create-zoom-meeting` (`recurrenceType: "weekly"`, `weeklyDays: "1"`, `duration: 120`, `createShortUrl: true`, `addToCalendar: true`).
- [ ] Post Template #6 in the KakaoTalk group every Sunday afternoon (and optionally send a ≤ 90B SMS reminder 1 hour before).
- [ ] Divide participants into ministry/fellowship teams (`1조`, `2조`, `3조`, …) and assign team leaders (조장), worship/media/medical/logistics roles.
- [ ] Track attendance if needed via `zoom-prayer-attendance`.

## Stage 5: Flights, Travel Insurance, Group T-Shirts & Rooming

- [ ] Share confirmed flight itinerary, baggage allowance (위탁/기내 수하물 kg), and terminal via Template #3.
- [ ] Run KakaoTalk poll for group T-shirt sizes (Template #7) and order with 2–3 spare sizes.
- [ ] Collect roommate preferences, medical needs, and food allergies (Template #8) and build the rooming table (pair seniors with care partners; avoid single-floor climbing issues).
- [ ] Submit finalized `passport_manifest.csv` + English name/DOB list for group travel insurance and airline ticketing.
- [ ] Confirm local SIM/eSIM/roaming guidance, voltage/adapter plug type, and ministry supplies packing split across suitcases.

## Stage 6: Pre-Departure Printouts, Name Tags & Airport Brief

- [ ] Generate Hancom-safe `.docx` + `.pdf` printouts via `print-forms-and-nametags`:
  - `nametags_8up`: Korean name + English passport name + role + team (`1조`) + hole-punch clearance + JLJ logo.
  - `roster_1page`: 1-page leader emergency roster (name, team, phone, emergency contact, room).
  - `lodging_table`: hotel/retreat rooming & key check-in table.
  - `team_signs_4up`: bus/group assembly signs if group >= 20.
- [ ] Post Template #9 (출국 전 최종 준비물 & 공항 집결 시간/카운터) 48 hours before departure and pin it as a KakaoTalk notice.

## Stage 7: On-Field Daily Ops & Post-Trip Debrief

- [ ] Assign a daily photo/video recorder and evening check-in headcount by team leader (`조장`).
- [ ] Keep digital copies of `passport_manifest.csv` and insurance certificates accessible to the trip leader ONLY (never posted in public chats).
- [ ] Within 48 hours of return, post Template #10 (귀국 감사 인사, 사진 앨범 링크, 간증 나눔 안내).
- [ ] Archive final headcount, budget settlement, and lessons learned for the next `(국가)` trip.

---

## Standard Mission Application Fields

Ensure cloned mission forms include these fields (each with both `ko` and `en` labels):

1. **한글 성명** (`name`, required)
2. **여권 영문 성명** (`short_text`, required — hint: `HONG GILDONG`)
3. **생년월일** (`date`, required)
4. **성별** (`single_choice`, required — `남 / 여`)
5. **휴대폰 번호** (`phone`, required, `phoneFormat: "kr"`)
6. **비상 연락처 (가족 이름·관계·전화번호)** (`short_text`, required)
7. **여권 번호 & 만료일** (`short_text` / `date`, description: `출국일 기준 만료일 6개월 이상 남아야 합니다.`)
8. **여권 사본 사진 업로드** (`file_upload`)
9. **건강 상태 / 지병 / 복용 약 / 음식 알레르기** (`long_text` — description: `없으면 '없음'으로 적어주세요.`)
10. **단체 티셔츠 사이즈** (`single_choice` — `S / M / L / XL / 2XL / 3XL`)
11. **해외 단기선교 경험 유무** (`single_choice` — `처음 / 1~2회 / 3회 이상`)
12. **희망 룸메이트 / 특이사항** (`short_text`, optional)
