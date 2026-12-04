# Sanctuary Layout Rules & Coordinate Conventions

## Contents

- Seat Coordinate Convention (`A-1-1`)
- Default Osanri Sanctuary Layout
- Custom `--layout` JSON Schema
- Deterministic Allocation Priority Hierarchy
- Excel 3-Sheet Contract & Printec Sticker Columns
- Summit DB Sync Payload (`bulk_assign_seats`)

---

## Seat Coordinate Convention (`A-1-1`)

Every seat uses the canonical 3-part Printec & Summit ID format:

```text
<ZONE>-<ROW>-<SEAT>
Example: C-1-1  (Zone C, Row 1, Seat 1)
         A-12-8 (Zone A, Row 12, Seat 8)
```

- **ZONE**: Single uppercase letter (`A`, `B`, `C`, `D`, `E`, `F`, or balcony `2A`, `2B` if configured) ordered left-to-right facing the pulpit.
- **ROW**: `1`-indexed front-to-back (`1` = closest to the pulpit/stage).
- **SEAT**: `1`-indexed left-to-right within each zone row (`1` and `seats_per_row` are the two **aisle seats**).

---

## Default Osanri Sanctuary Layout

When `--layout` is omitted, `scripts/allocate_and_verify.py` uses a standard 6-zone main sanctuary template (`A`–`F`, front-to-back):

| Zone | Position (Facing Pulpit) | Default Rows | Seats/Row | Capacity | Fill Priority |
| --- | --- | ---: | ---: | ---: | :---: |
| `C` | Center-Left (Prime) | 15 | 8 | 120 | 1st |
| `D` | Center-Right (Prime) | 15 | 8 | 120 | 2nd |
| `B` | Mid-Left | 15 | 7 | 105 | 3rd |
| `E` | Mid-Right | 15 | 7 | 105 | 4th |
| `A` | Far-Left | 12 | 6 | 72 | 5th |
| `F` | Far-Right | 12 | 6 | 72 | 6th |
| **Total** | | | | **594** | |

Always override with `--layout sanctuary_layout.json` whenever the actual hall's row counts, seats per row, camera/sound booths, or speaker-team reserved rows differ.

---

## Custom `--layout` JSON Schema

```json
{
  "venue_name": "오산리 최자실기념금식기도원 대성전",
  "zone_fill_order": ["C", "D", "B", "E", "A", "F"],
  "zones": [
    { "code": "A", "rows": 12, "seats_per_row": 6 },
    { "code": "B", "rows": 15, "seats_per_row": 7 },
    { "code": "C", "rows": 15, "seats_per_row": 8 },
    { "code": "D", "rows": 15, "seats_per_row": 8 },
    { "code": "E", "rows": 15, "seats_per_row": 7 },
    { "code": "F", "rows": 12, "seats_per_row": 6 }
  ],
  "blocked_seats": ["C-8-4", "C-8-5", "D-8-4", "D-8-5"],
  "blocked_rows": ["C-1", "D-1"],
  "accessibility_max_row": 4
}
```

- `blocked_seats`: Individual unavailable seats (pillars, tripod cameras, broken pews).
- `blocked_rows`: Entire rows reserved for speakers/interpreters/worship team (e.g., `"C-1"` blocks `C-1-1..C-1-8`). Note: explicit attendee `fixed_seat` entries are still allowed on blocked rows if explicitly requested for VIPs/pastors, OR leave row unblocked and use `fixed_seat`.
- `accessibility_max_row`: Front row ceiling preferred for `accessibility` (`배려석`) aisle seating (default `4`).

---

## Deterministic Allocation Priority Hierarchy

To guarantee repeatable results across runs (identical inputs → identical seat map):

1. **Fixed Seats (`fixed_seat`)**: Locked first. Script rejects duplicates or out-of-bounds coordinates immediately.
2. **Accessibility / Mobility Priority (`accessibility=Y`)**:
   - Allocated with their `group_id` companion(s) if any.
   - Prefers aisle seats (`seat == 1` or `seat == seats_per_row`) in rows `1..accessibility_max_row`, ordered by `zone_fill_order` then `row` ascending.
3. **Church & Family Contiguous Groups**:
   - Attendees are clustered by `church` (blank church placed in `개별/미지정` pool after named church clusters), and within each church by `group_id` (families/registration groups).
   - Church clusters sort deterministically by: `(earliest_avg_birth_year_band, -cluster_size, church_name)` so large senior-heavy church delegations sit cleanly near the front center without fragmenting.
   - Within a church cluster, each family `group_id` is placed contiguously on a single row whenever a row has `>= len(family)` consecutive open seats; if no single row fits, it spills cleanly into adjacent seats in the same zone and prints a warning.
4. **General / Individual Attendees**:
   - Sorted by `(birth_year ascending [seniors first], name, attendee_id)` and filled front-to-back along `zone_fill_order`.

---

## Excel 3-Sheet Contract & Printec Sticker Columns

The generated `.xlsx` ALWAYS contains these exact 3 sheets verified 1:1 against each other:

1. **`좌석표` (Visual Sanctuary Map)**:
   - One section block per Zone (ordered left-to-right `A`..`F` or vertical zone blocks clearly titled `[C구역]`, rows `1열..N열`, columns `1번..M번`).
   - Each occupied cell contains `C-1-1 홍길동` (or `C-1-1 홍길동 (#102)` when `홍길동` is a 동명이인 so the verifier and staff distinguish every person unambiguously).
   - Blocked seats show `[사용불가]`; open seats remain blank.
2. **`배정명단` (Master Roster)**:
   - Columns: `좌석번호`, `구역`, `열`, `번`, `참가자ID`, `성명`, `소속교회`, `그룹ID`, `출생연도`, `배려석`, `비고`.
   - Sorted by `(구역, 열, 번)`.
3. **`라벨출력_프린텍` (Printec Label Merge Sheet)**:
   - Columns: `좌석번호`, `성명`, `소속교회`, `구역`, `열`, `번`, `라벨문구` (e.g., `C-1-1 | 홍길동 (송파)`).
   - Exact 1:1 row parity with `배정명단`, ready for Printec Label Maker mail-merge (`V3210` / `V3230` / standard A4 peel-off stickers).

---

## Summit DB Sync Payload (`bulk_assign_seats`)

When `--db-sync-json` is passed, the script writes a ready-to-review JSON matching JLJM Admin MCP `manage-summit-attendee`:

```json
{
  "action": "bulk_assign_seats",
  "seatAssignments": [
    { "attendeeId": 101, "seatNumber": "C-1-1" },
    { "attendeeId": 102, "seatNumber": "C-1-2" }
  ]
}
```

Rows whose `attendee_id` is not a positive integer are omitted from `seatAssignments` and reported in `skippedNonNumericIds` so DB sync never fails Zod validation.
