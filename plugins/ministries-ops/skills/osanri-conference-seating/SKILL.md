---
name: osanri-conference-seating
description: Deterministic sanctuary seat allocator and zero-duplicate verifier for Just Like Jesus Ministries conferences (Osanri prayer mountain, Gwanglim, and summit main sanctuaries) generating styled Excel seating charts (좌석표), master rosters (배정명단), Printec A-1-1 sticker sheets (라벨출력_프린텍), and optional Summit DB bulk seat-sync payloads. Use when assigning, updating, or auditing conference sanctuary seats — including "오산리 좌석배정", "성전 좌석표", "배정명단 만들어줘", "프린텍 라벨", "좌석 중복 확인", "교회별/가족별 좌석", or Summit seat assignment.
---

# Osanri & Sanctuary Conference Seat Allocation

Deterministic seat assignment and verification workflow for large JLJM conferences. Uses the bundled `scripts/allocate_and_verify.py` allocator and invariant verifier to permanently prevent `좌석표` ↔ `배정명단` drift, double-booked seats, split families, and 동명이인 (same-name) collisions.

## Core Rule: Never Edit `좌석표` or `배정명단` Independently

Seat-drift bugs happen whenever one sheet is manually tweaked without regenerating or verifying the other. Always run `scripts/allocate_and_verify.py` as the single source of truth — and if a spreadsheet was edited externally, run `verify` before printing Printec stickers or syncing to the Summit DB.

## Workflow

```
Seating Allocation Progress:
- [ ] 1. Gather attendee roster (CSV/JSON or Summit MCP search-summit-attendees)
- [ ] 2. Confirm sanctuary layout (zones, rows, seats/row, reserved/camera blocks)
- [ ] 3. Run scripts/allocate_and_verify.py allocate (auto-runs 1:1 invariant check)
- [ ] 4. Review summary (capacity, church/family cohesion, 동명이인 tags, accessibility seats)
- [ ] 5. Handle seat swap requests via fixed_seat overrides -> re-run allocate + verify
- [ ] 6. (Optional) Confirm explicitly with user before bulk_assign_seats Summit DB sync
```

### Step 1: Prepare Normalized Attendee Input

Export or normalize attendees into UTF-8 CSV (or JSON array) with these columns:

| Column | Required | Notes |
| --- | --- | --- |
| `attendee_id` | Recommended | Unique numeric/string ID (e.g., Summit `attendeeId` or `R001`). Auto-generated if omitted, but required for DB sync and 동명이인 safety. |
| `name` | **Yes** | Korean/English display name |
| `church` | Optional | Church / campus / organization (grouped together deterministically) |
| `group_id` | Optional | Family or registration group ID (kept contiguous on the same row) |
| `birth_year` | Optional | 4-digit year (e.g., `1958`); older seniors prioritize closer front rows |
| `accessibility` | Optional | `Y` / `true` / `1` / `배려석` for wheelchair, walker, or mobility aisle priority |
| `fixed_seat` | Optional | Pre-locked seat code (e.g., `C-1-1`) for pastors, VIPs, or confirmed swaps |
| `note` | Optional | Free-form note carried to `배정명단` |

If pulling from an active JLJM Summit, fetch verified attendees via `search-summit-attendees` (`summitId`) to capture real `attendeeId` values.

### Step 2: Confirm Sanctuary Layout

Read [references/sanctuary-layout.md](references/sanctuary-layout.md) for the default Osanri main sanctuary zone layout (`A`–`F`), center-first fill priority (`C → D → B → E → A → F`), blocked/camera seat syntax, and how to customize `--layout layout.json` for different venues (e.g., Gwanglim or 2F balcony).

### Step 3: Allocate & Verify Deterministically

Invoke the bundled script via `python3` (zero external dependencies required — writes genuine multi-sheet styled `.xlsx` directly):

```bash
python3 scripts/allocate_and_verify.py allocate \
  --attendees attendees.csv \
  --output osanri_seating.xlsx \
  --layout sanctuary_layout.json \
  --db-sync-json bulk_assign_seats.json
```

The script deterministically:
1. Locks all `fixed_seat` reservations first (failing immediately if any two attendees claim the same fixed seat or an invalid/blocked seat).
2. Assigns `accessibility` (`배려석`) attendees + their family `group_id` to front-row aisle seats.
3. Places church clusters and family groups contiguously (keeping families on the same row whenever `group_size <= seats_per_row`), ordering older senior cohorts closer to the front.
4. Disambiguates 동명이인 (duplicate names) automatically on `좌석표` cells (`A-1-1 홍길동 (#102)`).
5. Writes 3 sheets into one `.xlsx`: **`좌석표`**, **`배정명단`**, and **`라벨출력_프린텍`** (`A-1-1` sticker format).
6. **Automatically runs the 5-point invariant verifier** — exits non-zero if ANY drift or duplicate exists.

### Step 4: Standalone Verification After Any Manual Edit

If staff edited the Excel workbook manually in Excel or Hancom Cell, ALWAYS verify it before printing stickers or uploading:

```bash
python3 scripts/allocate_and_verify.py verify --xlsx osanri_seating.xlsx
```

Any duplicate seat, duplicate attendee ID, orphan seat on `좌석표`, missing row in `배정명단`, or Printec label mismatch causes **exit code `1`** with exact cell/row diagnostics.

### Step 5: Optional Summit DB Sync (`manage-summit-attendee`)

Only when the user explicitly requests syncing seat numbers into the Summit portal:
1. Confirm `verify` exited `0` and every `attendeeId` in `bulk_assign_seats.json` is a valid positive integer from `search-summit-attendees`.
2. Show the user total seat count, zone distribution, and 5 sample assignments (`attendeeId`, `name`, `seatNumber`), then ask: **"총 N명의 좌석을 서밋 DB에 일괄 반영할까요?"**
3. Only after explicit approval, call `manage-summit-attendee({ action: "bulk_assign_seats", seatAssignments: [...] })` (chunk in batches of ~200 if large).

## Non-Negotiable Guardrails

- **Zero drift tolerance**: Never deliver a seating `.xlsx` unless `scripts/allocate_and_verify.py verify` exits `0`.
- **Never guess 동명이인**: Always preserve unique `attendee_id` so two people with the same Korean name never merge or overwrite each other.
- **No silent overflow**: If attendee count exceeds usable sanctuary seats, stop and report the exact deficit (`needed vs available`) so staff can unlock reserve rows or add balcony zones.
- **Confirm before DB write**: Never call `manage-summit-attendee(bulk_assign_seats)` without explicit user confirmation.

## Pre-Delivery Verification Checklist

- [ ] `scripts/allocate_and_verify.py verify` exited `0` (`ALL INVARIANTS PASS`).
- [ ] Zero duplicate seat codes across `좌석표`, `배정명단`, and `라벨출력_프린텍`.
- [ ] Every `accessibility` (`배려석`) attendee placed on a front/aisle seat.
- [ ] Every family `group_id` checked for contiguous same-row placement (any split noted clearly).
- [ ] 동명이인 attendees visibly disambiguated and mapped to distinct `attendee_id` rows.
- [ ] If DB sync requested: user explicitly confirmed before `manage-summit-attendee(bulk_assign_seats)`.

## References

- **Sanctuary zone/row layout rules, priority hierarchy, custom `--layout` JSON schema & Printec label spec** — read [references/sanctuary-layout.md](references/sanctuary-layout.md) before configuring a new venue or customizing blocked/VIP seats.
