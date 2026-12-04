#!/usr/bin/env python3
"""
Deterministic sanctuary seat allocator and mandatory zero-duplicate verifier for JLJM conferences.

Outputs a styled 3-sheet Excel workbook (.xlsx):
  1. 좌석표           : Visual sanctuary seat grid by zone/row/seat
  2. 배정명단         : Sorted master attendee-to-seat table
  3. 라벨출력_프린텍   : Printec A-1-1 sticker mail-merge sheet

Optionally emits a JSON payload for JLJM MCP `manage-summit-attendee(bulk_assign_seats)`.

Zero mandatory external dependencies: uses pure Python stdlib OOXML (.xlsx) writer & reader
so it runs reliably on Claude.ai, macOS, Linux, and Windows without requiring openpyxl.
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import sys
import xml.etree.ElementTree as ET
import zipfile
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any
from xml.sax.saxutils import escape

# ---------------------------------------------------------------------------
# Constants & Default Osanri Sanctuary Layout
# ---------------------------------------------------------------------------
DEFAULT_LAYOUT: dict[str, Any] = {
    "venue_name": "오산리 대성전 (기본 레이아웃)",
    "zone_fill_order": ["C", "D", "B", "E", "A", "F"],
    "zones": [
        {"code": "A", "rows": 12, "seats_per_row": 6},
        {"code": "B", "rows": 15, "seats_per_row": 7},
        {"code": "C", "rows": 15, "seats_per_row": 8},
        {"code": "D", "rows": 15, "seats_per_row": 8},
        {"code": "E", "rows": 15, "seats_per_row": 7},
        {"code": "F", "rows": 12, "seats_per_row": 6},
    ],
    "blocked_seats": [],
    "blocked_rows": [],
    "accessibility_max_row": 4,
}

# Canonical seat format: ZONE-ROW-SEAT (e.g., A-1-1, C-12-8, 2A-3-4)
SEAT_CODE_RE = re.compile(r"^([A-Z0-9]+)-(\d+)-(\d+)$")
# Cell format on 좌석표: "<SEAT_CODE> <NAME>" or "<SEAT_CODE> <NAME> (#<ID>)"
MAP_CELL_RE = re.compile(r"^([A-Z0-9]+-\d+-\d+)\s+(.+?)(?:\s+\(#([^)]+)\))?$")

SHEET_MAP = "좌석표"
SHEET_ROSTER = "배정명단"
SHEET_PRINTEC = "라벨출력_프린텍"
BLOCKED_MARKER = "[사용불가]"

# Seniors born on or before this year receive priority front-band consideration within groups
SENIOR_DEFAULT_YEAR = 1990

SS_NS = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
REL_NS = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
PKG_REL_NS = "http://schemas.openxmlformats.org/package/2006/relationships"


@dataclass
class Attendee:
    attendee_id: str
    name: str
    church: str = ""
    group_id: str = ""
    birth_year: int | None = None
    accessibility: bool = False
    fixed_seat: str = ""
    note: str = ""


@dataclass
class ZoneDef:
    code: str
    rows: int
    seats_per_row: int


@dataclass
class LayoutConfig:
    venue_name: str
    zones: list[ZoneDef]
    zone_fill_order: list[str]
    blocked_seats: set[str] = field(default_factory=set)
    accessibility_max_row: int = 4

    def zone_by_code(self, code: str) -> ZoneDef:
        for z in self.zones:
            if z.code == code:
                return z
        raise ValueError(f"Unknown zone code: {code}")

    def all_valid_seats(self) -> set[str]:
        seats: set[str] = set()
        for z in self.zones:
            for r in range(1, z.rows + 1):
                for s in range(1, z.seats_per_row + 1):
                    seats.add(f"{z.code}-{r}-{s}")
        return seats


# ---------------------------------------------------------------------------
# Input Parsing
# ---------------------------------------------------------------------------

def parse_bool(value: Any) -> bool:
    if isinstance(value, bool):
        return value
    s = str(value or "").strip().lower()
    return s in {"y", "yes", "true", "1", "o", "예", "배려", "배려석", "휠체어"}


def parse_birth_year(value: Any) -> int | None:
    s = str(value or "").strip()
    if not s:
        return None
    m = re.search(r"(19\d{2}|20\d{2})", s)
    if m:
        return int(m.group(1))
    # Support age fallback only if 1-3 digit integer in plausible age range? Avoid guessing year; require 4-digit year.
    return None


def load_layout(path: Path | None) -> LayoutConfig:
    raw = json.loads(path.read_text(encoding="utf-8")) if path else DEFAULT_LAYOUT
    zones = [
        ZoneDef(
            code=str(z["code"]).strip().upper(),
            rows=int(z["rows"]),
            seats_per_row=int(z["seats_per_row"]),
        )
        for z in raw["zones"]
    ]
    zone_codes = [z.code for z in zones]
    fill_order = [str(c).strip().upper() for c in raw.get("zone_fill_order", zone_codes)]
    for c in fill_order:
        if c not in zone_codes:
            raise ValueError(f"zone_fill_order contains undefined zone '{c}'")
    for c in zone_codes:
        if c not in fill_order:
            fill_order.append(c)

    blocked = {str(s).strip().upper() for s in raw.get("blocked_seats", [])}
    zone_map = {z.code: z for z in zones}
    for row_spec in raw.get("blocked_rows", []):
        parts = str(row_spec).strip().upper().split("-")
        if len(parts) != 2 or parts[0] not in zone_map:
            raise ValueError(f"Invalid blocked_rows entry '{row_spec}' (expected e.g. 'C-1')")
        z = zone_map[parts[0]]
        r_num = int(parts[1])
        for s_num in range(1, z.seats_per_row + 1):
            blocked.add(f"{z.code}-{r_num}-{s_num}")

    return LayoutConfig(
        venue_name=str(raw.get("venue_name", "성전 좌석배정")),
        zones=zones,
        zone_fill_order=fill_order,
        blocked_seats=blocked,
        accessibility_max_row=int(raw.get("accessibility_max_row", 4)),
    )


def load_attendees(path: Path) -> list[Attendee]:
    if not path.is_file():
        raise FileNotFoundError(f"Attendees file not found: {path}")

    raw_rows: list[dict[str, Any]]
    if path.suffix.lower() == ".json":
        data = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(data, list):
            raise ValueError("JSON attendees file must contain an array of attendee objects.")
        raw_rows = data
    else:
        with path.open("r", encoding="utf-8-sig", newline="") as fh:
            raw_rows = list(csv.DictReader(fh))

    attendees: list[Attendee] = []
    seen_ids: set[str] = set()
    for idx, row in enumerate(raw_rows, start=1):
        name = str(row.get("name") or row.get("성명") or row.get("이름") or "").strip()
        if not name:
            continue
        raw_id = str(row.get("attendee_id") or row.get("attendeeId") or row.get("참가자ID") or row.get("id") or "").strip()
        aid = raw_id if raw_id else f"R{idx:04d}"
        if aid in seen_ids:
            raise ValueError(f"Duplicate attendee_id '{aid}' in input roster (row {idx}, name '{name}').")
        seen_ids.add(aid)

        attendees.append(
            Attendee(
                attendee_id=aid,
                name=name,
                church=str(row.get("church") or row.get("소속교회") or row.get("교회") or row.get("소속") or "").strip(),
                group_id=str(row.get("group_id") or row.get("groupId") or row.get("그룹ID") or row.get("가족") or "").strip(),
                birth_year=parse_birth_year(row.get("birth_year") or row.get("출생연도") or row.get("생년월일")),
                accessibility=parse_bool(row.get("accessibility") or row.get("배려석")),
                fixed_seat=str(row.get("fixed_seat") or row.get("고정좌석") or "").strip().upper(),
                note=str(row.get("note") or row.get("비고") or "").strip(),
            )
        )

    if not attendees:
        raise ValueError(f"No valid attendees found in {path}")
    return attendees


# ---------------------------------------------------------------------------
# Deterministic Seat Allocation Engine
# ---------------------------------------------------------------------------

def seat_sort_key(seat_code: str, zone_order_idx: dict[str, int]) -> tuple[int, int, int]:
    m = SEAT_CODE_RE.match(seat_code)
    if not m:
        return (999, 999, 999)
    return (zone_order_idx.get(m.group(1), 999), int(m.group(2)), int(m.group(3)))


def allocate_seats(
    attendees: list[Attendee], layout: LayoutConfig
) -> tuple[dict[str, Attendee], list[str]]:
    """
    Deterministically assign every attendee to a unique valid seat.
    Returns (seat_to_attendee, warnings).
    """
    valid_seats = layout.all_valid_seats()
    seat_to_att: dict[str, Attendee] = {}
    assigned_ids: set[str] = set()
    warnings: list[str] = []

    # Pre-check total capacity (fixed seats on blocked rows are still allowed, so check against usable + fixed-on-blocked)
    fixed_on_blocked = sum(1 for a in attendees if a.fixed_seat and a.fixed_seat in layout.blocked_seats)
    usable_capacity = len(valid_seats - layout.blocked_seats) + fixed_on_blocked
    if len(attendees) > usable_capacity:
        raise ValueError(
            f"Insufficient sanctuary capacity: {len(attendees)} attendees require seats, "
            f"but only {usable_capacity} usable seats exist (total {len(valid_seats)}, blocked {len(layout.blocked_seats)})."
        )

    # 1. Lock explicit fixed_seat assignments first
    for att in attendees:
        if not att.fixed_seat:
            continue
        if att.fixed_seat not in valid_seats:
            raise ValueError(f"Invalid fixed_seat '{att.fixed_seat}' for {att.name} ({att.attendee_id}).")
        if att.fixed_seat in seat_to_att:
            other = seat_to_att[att.fixed_seat]
            raise ValueError(
                f"Duplicate fixed_seat '{att.fixed_seat}' claimed by both "
                f"{other.name} ({other.attendee_id}) and {att.name} ({att.attendee_id})."
            )
        seat_to_att[att.fixed_seat] = att
        assigned_ids.add(att.attendee_id)

    def is_open(seat_code: str) -> bool:
        return seat_code not in layout.blocked_seats and seat_code not in seat_to_att

    def find_contiguous_run(
        count: int,
        zone_codes: list[str],
        max_row: int | None = None,
        require_aisle: bool = False,
    ) -> list[str] | None:
        """Find first contiguous open block of `count` seats on a single row."""
        max_rows_overall = max(z.rows for z in layout.zones)
        row_limit = min(max_row, max_rows_overall) if max_row else max_rows_overall
        for r in range(1, row_limit + 1):
            for zc in zone_codes:
                z = layout.zone_by_code(zc)
                if r > z.rows or count > z.seats_per_row:
                    continue
                # Candidate start positions: if require_aisle, check left aisle (1) and right aisle (seats_per_row - count + 1)
                if require_aisle:
                    starts = [1]
                    right_start = z.seats_per_row - count + 1
                    if right_start != 1:
                        starts.append(right_start)
                else:
                    starts = list(range(1, z.seats_per_row - count + 2))
                for start in starts:
                    block = [f"{zc}-{r}-{s}" for s in range(start, start + count)]
                    if all(is_open(sc) for sc in block):
                        return block
        return None

    def open_seats_ordered(zone_codes: list[str], front_first: bool = True) -> list[str]:
        seats: list[str] = []
        if front_first:
            max_r = max(z.rows for z in layout.zones)
            for r in range(1, max_r + 1):
                for zc in zone_codes:
                    z = layout.zone_by_code(zc)
                    if r <= z.rows:
                        for s in range(1, z.seats_per_row + 1):
                            sc = f"{zc}-{r}-{s}"
                            if is_open(sc):
                                seats.append(sc)
        else:
            for zc in zone_codes:
                z = layout.zone_by_code(zc)
                for r in range(1, z.rows + 1):
                    for s in range(1, z.seats_per_row + 1):
                        sc = f"{zc}-{r}-{s}"
                        if is_open(sc):
                            seats.append(sc)
        return seats

    def place_unit(unit: list[Attendee], prefer_zones: list[str], require_aisle: bool = False, max_row: int | None = None) -> None:
        # Sort members deterministically inside a family/group (accessibility first, then seniors, then name/id)
        ordered = sorted(
            unit,
            key=lambda a: (0 if a.accessibility else 1, a.birth_year or 9999, a.name, a.attendee_id),
        )
        block = find_contiguous_run(len(ordered), prefer_zones, max_row=max_row, require_aisle=require_aisle)
        if block is None and (require_aisle or max_row is not None):
            # Relax row limit while keeping aisle preference
            block = find_contiguous_run(len(ordered), prefer_zones, max_row=None, require_aisle=require_aisle)
        if block is None:
            # Relax aisle preference across all zones
            block = find_contiguous_run(len(ordered), layout.zone_fill_order, max_row=None, require_aisle=False)
        if block is not None:
            # If a multi-person accessibility unit sits on the right aisle, reverse so the
            # accessibility member occupies the actual aisle end (last seat of the row).
            if require_aisle and len(ordered) > 1:
                m_first = SEAT_CODE_RE.match(block[0])
                m_last = SEAT_CODE_RE.match(block[-1])
                if m_first and m_last:
                    z_def = layout.zone_by_code(m_first.group(1))
                    if int(m_first.group(3)) > 1 and int(m_last.group(3)) == z_def.seats_per_row:
                        ordered = list(reversed(ordered))
            for att, sc in zip(ordered, block):
                seat_to_att[sc] = att
                assigned_ids.add(att.attendee_id)
            return

        # Fallback for oversized family/group (> row width or fragmented remaining seats): split across nearest open seats
        warnings.append(
            f"Group split across multiple rows: {', '.join(a.name for a in ordered)} (size={len(ordered)})"
        )
        nearest = open_seats_ordered(prefer_zones, front_first=False)
        if len(nearest) < len(ordered):
            nearest = open_seats_ordered(layout.zone_fill_order, front_first=True)
        for att, sc in zip(ordered, nearest):
            seat_to_att[sc] = att
            assigned_ids.add(att.attendee_id)

    # Group unassigned attendees into atomic family/group units
    remaining = [a for a in attendees if a.attendee_id not in assigned_ids]
    grouped_by_key: dict[str, list[Attendee]] = defaultdict(list)
    for att in remaining:
        unit_key = f"G::{att.church}::{att.group_id}" if att.group_id else f"SOLO::{att.attendee_id}"
        grouped_by_key[unit_key].append(att)

    all_units = list(grouped_by_key.values())

    # 2. Accessibility units first (front aisle priority)
    access_units = [u for u in all_units if any(a.accessibility for a in u)]
    access_units.sort(
        key=lambda u: (
            min(a.birth_year or 9999 for a in u),
            -len(u),
            u[0].church,
            u[0].name,
            u[0].attendee_id,
        )
    )
    for unit in access_units:
        place_unit(unit, layout.zone_fill_order, require_aisle=True, max_row=layout.accessibility_max_row)

    # 3. Church-clustered units (non-empty church), ordered by senior age band -> cluster size desc -> church name
    normal_units = [u for u in all_units if not any(a.accessibility for a in u)]
    church_clusters: dict[str, list[list[Attendee]]] = defaultdict(list)
    solo_no_church: list[list[Attendee]] = []
    for unit in normal_units:
        ch = unit[0].church
        if ch:
            church_clusters[ch].append(unit)
        else:
            solo_no_church.append(unit)

    def cluster_sort_key(item: tuple[str, list[list[Attendee]]]) -> tuple[int, int, str]:
        ch_name, units = item
        members = [a for u in units for a in u]
        years = [a.birth_year for a in members if a.birth_year is not None]
        avg_year = int(sum(years) / len(years)) if years else SENIOR_DEFAULT_YEAR
        # Bucket avg year in 10-year bands so larger delegations stay cohesive while senior delegations sit forward
        return (avg_year // 10, -len(members), ch_name)

    for ch_name, units in sorted(church_clusters.items(), key=cluster_sort_key):
        # Choose zone with best remaining capacity in zone_fill_order to keep church together
        total_need = sum(len(u) for u in units)
        zone_caps = [
            (
                zc,
                sum(
                    1
                    for r in range(1, layout.zone_by_code(zc).rows + 1)
                    for s in range(1, layout.zone_by_code(zc).seats_per_row + 1)
                    if is_open(f"{zc}-{r}-{s}")
                ),
            )
            for zc in layout.zone_fill_order
        ]
        # Prefer first zone in priority order that can fit the whole church cluster; else keep default fill order
        fitting_zones = [zc for zc, cap in zone_caps if cap >= total_need]
        prefer_order = (
            [fitting_zones[0]] + [zc for zc in layout.zone_fill_order if zc != fitting_zones[0]]
            if fitting_zones
            else list(layout.zone_fill_order)
        )

        # Within church: place families (size > 1) before singles, seniors forward
        units.sort(
            key=lambda u: (
                0 if len(u) > 1 else 1,
                min(a.birth_year or 9999 for a in u),
                -len(u),
                u[0].name,
                u[0].attendee_id,
            )
        )
        for unit in units:
            place_unit(unit, prefer_order, require_aisle=False)

    # 4. General attendees with no church affiliation (families first, then seniors front-to-back)
    solo_no_church.sort(
        key=lambda u: (
            0 if len(u) > 1 else 1,
            min(a.birth_year or 9999 for a in u),
            -len(u),
            u[0].name,
            u[0].attendee_id,
        )
    )
    for unit in solo_no_church:
        place_unit(unit, layout.zone_fill_order, require_aisle=False)

    return seat_to_att, warnings


# ---------------------------------------------------------------------------
# Pure-Stdlib OOXML .xlsx Writer (Styled Multi-Sheet)
# ---------------------------------------------------------------------------

def col_letter(col_idx_1based: int) -> str:
    res = ""
    n = col_idx_1based
    while n > 0:
        n, rem = divmod(n - 1, 26)
        res = chr(65 + rem) + res
    return res


def build_sheet_xml(
    rows: list[list[tuple[Any, int]]],
    col_widths: list[float],
    freeze_row: int = 0,
) -> str:
    """Build SpreadsheetML worksheet XML using inlineStr (UTF-8 Korean safe, zero sharedStrings corruption)."""
    cols_xml = "".join(
        f'<col min="{i}" max="{i}" width="{w:.1f}" customWidth="1"/>'
        for i, w in enumerate(col_widths, start=1)
    )
    sheet_views = (
        f'<sheetViews><sheetView workbookViewId="0">'
        f'<pane ySplit="{freeze_row}" topLeftCell="A{freeze_row + 1}" activePane="bottomLeft" state="frozen"/>'
        f'</sheetView></sheetViews>'
        if freeze_row > 0
        else '<sheetViews><sheetView workbookViewId="0"/></sheetViews>'
    )

    row_xml_parts: list[str] = []
    for r_idx, row in enumerate(rows, start=1):
        cells_xml: list[str] = []
        for c_idx, (val, style_id) in enumerate(row, start=1):
            ref = f"{col_letter(c_idx)}{r_idx}"
            if val is None or val == "":
                cells_xml.append(f'<c r="{ref}" s="{style_id}"/>')
            elif isinstance(val, (int, float)) and not isinstance(val, bool):
                cells_xml.append(f'<c r="{ref}" s="{style_id}"><v>{val}</v></c>')
            else:
                text = escape(str(val))
                cells_xml.append(
                    f'<c r="{ref}" s="{style_id}" t="inlineStr"><is><t xml:space="preserve">{text}</t></is></c>'
                )
        row_xml_parts.append(f'<row r="{r_idx}">{"".join(cells_xml)}</row>')

    return (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        f'<worksheet xmlns="{SS_NS}">'
        f"{sheet_views}"
        f"<cols>{cols_xml}</cols>"
        f'<sheetData>{"".join(row_xml_parts)}</sheetData>'
        "</worksheet>"
    )


def write_seating_xlsx(
    output_path: Path,
    layout: LayoutConfig,
    seat_to_att: dict[str, Attendee],
) -> None:
    """Write styled 3-sheet .xlsx: 좌석표, 배정명단, 라벨출력_프린텍."""
    # Styles index map:
    # 0 = default
    # 1 = title banner (bold 13pt, navy bg, white text)
    # 2 = header cell (bold 10pt, light slate bg, thin border, centered)
    # 3 = data cell left (10pt, thin border)
    # 4 = data cell center (10pt, thin border, centered)
    # 5 = accessibility / highlight cell (10pt, soft yellow bg, thin border, centered)
    # 6 = blocked seat cell (10pt, gray bg, muted text, thin border, centered)
    # 7 = occupied seat cell (10pt, light blue bg, thin border, centered)
    # 8 = zone header (bold 11pt, crimson tint bg, thin border)

    # Identify 동명이인 (duplicate names) so 좌석표 disambiguates them with (#attendee_id)
    name_counts = Counter(att.name for att in seat_to_att.values())

    def format_map_label(seat_code: str, att: Attendee) -> str:
        if name_counts[att.name] > 1:
            return f"{seat_code} {att.name} (#{att.attendee_id})"
        return f"{seat_code} {att.name}"

    # --- Sheet 1: 좌석표 (Zone blocks cleanly laid out top-to-bottom) ---
    max_seats = max(z.seats_per_row for z in layout.zones)
    map_rows: list[list[tuple[Any, int]]] = [
        [(f"{layout.venue_name} — 좌석표 (총 배정 {len(seat_to_att)}명)", 1)] + [("", 1)] * max_seats,
        [("", 0)],
    ]
    for z in layout.zones:
        zone_occ = sum(
            1
            for r in range(1, z.rows + 1)
            for s in range(1, z.seats_per_row + 1)
            if f"{z.code}-{r}-{s}" in seat_to_att
        )
        map_rows.append(
            [(f"[{z.code}구역] ({zone_occ}/{z.rows * z.seats_per_row}석)", 8)]
            + [(f"{s}번", 2) for s in range(1, z.seats_per_row + 1)]
            + [("", 0)] * (max_seats - z.seats_per_row)
        )
        for r in range(1, z.rows + 1):
            row_cells: list[tuple[Any, int]] = [(f"{r}열", 2)]
            for s in range(1, z.seats_per_row + 1):
                sc = f"{z.code}-{r}-{s}"
                if sc in seat_to_att:
                    att = seat_to_att[sc]
                    style = 5 if att.accessibility else 7
                    row_cells.append((format_map_label(sc, att), style))
                elif sc in layout.blocked_seats:
                    row_cells.append((BLOCKED_MARKER, 6))
                else:
                    row_cells.append(("", 4))
            row_cells.extend([("", 0)] * (max_seats - z.seats_per_row))
            map_rows.append(row_cells)
        map_rows.append([("", 0)])

    map_widths = [12.0] + [20.0] * max_seats

    # --- Sheet 2: 배정명단 ---
    zone_order_idx = {z.code: i for i, z in enumerate(layout.zones)}
    sorted_items = sorted(seat_to_att.items(), key=lambda kv: seat_sort_key(kv[0], zone_order_idx))

    roster_rows: list[list[tuple[Any, int]]] = [
        [
            ("좌석번호", 2),
            ("구역", 2),
            ("열", 2),
            ("번", 2),
            ("참가자ID", 2),
            ("성명", 2),
            ("소속교회", 2),
            ("그룹ID", 2),
            ("출생연도", 2),
            ("배려석", 2),
            ("비고", 2),
        ]
    ]
    printec_rows: list[list[tuple[Any, int]]] = [
        [
            ("좌석번호", 2),
            ("성명", 2),
            ("소속교회", 2),
            ("구역", 2),
            ("열", 2),
            ("번", 2),
            ("라벨문구", 2),
        ]
    ]

    for sc, att in sorted_items:
        m = SEAT_CODE_RE.match(sc)
        assert m is not None
        z_code, r_num, s_num = m.group(1), int(m.group(2)), int(m.group(3))
        row_style = 5 if att.accessibility else 4
        left_style = 5 if att.accessibility else 3
        roster_rows.append(
            [
                (sc, row_style),
                (z_code, row_style),
                (r_num, row_style),
                (s_num, row_style),
                (att.attendee_id, row_style),
                (att.name, row_style),
                (att.church, left_style),
                (att.group_id, row_style),
                (att.birth_year if att.birth_year is not None else "", row_style),
                ("Y" if att.accessibility else "", row_style),
                (att.note, left_style),
            ]
        )
        church_tag = f" ({att.church})" if att.church else ""
        printec_rows.append(
            [
                (sc, 4),
                (att.name, 4),
                (att.church, 3),
                (z_code, 4),
                (r_num, 4),
                (s_num, 4),
                (f"{sc} | {att.name}{church_tag}", 3),
            ]
        )

    roster_widths = [12.0, 8.0, 6.0, 6.0, 12.0, 14.0, 20.0, 12.0, 10.0, 8.0, 24.0]
    printec_widths = [12.0, 14.0, 20.0, 8.0, 6.0, 6.0, 30.0]

    styles_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        f'<styleSheet xmlns="{SS_NS}">'
        '<fonts count="4">'
        '<font><sz val="10"/><name val="Malgun Gothic"/></font>'
        '<font><b/><sz val="13"/><color rgb="FFFFFFFF"/><name val="Malgun Gothic"/></font>'
        '<font><b/><sz val="10"/><color rgb="FF1E293B"/><name val="Malgun Gothic"/></font>'
        '<font><sz val="10"/><color rgb="FF64748B"/><name val="Malgun Gothic"/></font>'
        '</fonts>'
        '<fills count="7">'
        '<fill><patternFill patternType="none"/></fill>'
        '<fill><patternFill patternType="gray125"/></fill>'
        '<fill><patternFill patternType="solid"><fgColor rgb="FF1E293B"/></patternFill></fill>'
        '<fill><patternFill patternType="solid"><fgColor rgb="FFE2E8F0"/></patternFill></fill>'
        '<fill><patternFill patternType="solid"><fgColor rgb="FFFFF2CC"/></patternFill></fill>'
        '<fill><patternFill patternType="solid"><fgColor rgb="FFF1F5F9"/></patternFill></fill>'
        '<fill><patternFill patternType="solid"><fgColor rgb="FFEFF6FF"/></patternFill></fill>'
        '</fills>'
        '<borders count="2">'
        '<border><left/><right/><top/><bottom/><diagonal/></border>'
        '<border>'
        '<left style="thin"><color rgb="FFCBD5E1"/></left>'
        '<right style="thin"><color rgb="FFCBD5E1"/></right>'
        '<top style="thin"><color rgb="FFCBD5E1"/></top>'
        '<bottom style="thin"><color rgb="FFCBD5E1"/></bottom>'
        '<diagonal/></border>'
        '</borders>'
        '<cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs>'
        '<cellXfs count="9">'
        '<xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0"/>'
        '<xf numFmtId="0" fontId="1" fillId="2" borderId="0" xfId="0" applyFont="1" applyFill="1"/>'
        '<xf numFmtId="0" fontId="2" fillId="3" borderId="1" xfId="0" applyFont="1" applyFill="1" applyBorder="1" applyAlignment="1"><alignment horizontal="center" vertical="center"/></xf>'
        '<xf numFmtId="0" fontId="0" fillId="0" borderId="1" xfId="0" applyBorder="1" applyAlignment="1"><alignment horizontal="left" vertical="center"/></xf>'
        '<xf numFmtId="0" fontId="0" fillId="0" borderId="1" xfId="0" applyBorder="1" applyAlignment="1"><alignment horizontal="center" vertical="center"/></xf>'
        '<xf numFmtId="0" fontId="0" fillId="4" borderId="1" xfId="0" applyFill="1" applyBorder="1" applyAlignment="1"><alignment horizontal="center" vertical="center"/></xf>'
        '<xf numFmtId="0" fontId="3" fillId="5" borderId="1" xfId="0" applyFont="1" applyFill="1" applyBorder="1" applyAlignment="1"><alignment horizontal="center" vertical="center"/></xf>'
        '<xf numFmtId="0" fontId="0" fillId="6" borderId="1" xfId="0" applyFill="1" applyBorder="1" applyAlignment="1"><alignment horizontal="center" vertical="center"/></xf>'
        '<xf numFmtId="0" fontId="2" fillId="4" borderId="1" xfId="0" applyFont="1" applyFill="1" applyBorder="1" applyAlignment="1"><alignment horizontal="center" vertical="center"/></xf>'
        '</cellXfs>'
        '</styleSheet>'
    )

    workbook_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        f'<workbook xmlns="{SS_NS}" xmlns:r="{REL_NS}">'
        '<sheets>'
        f'<sheet name="{escape(SHEET_MAP)}" sheetId="1" r:id="rId1"/>'
        f'<sheet name="{escape(SHEET_ROSTER)}" sheetId="2" r:id="rId2"/>'
        f'<sheet name="{escape(SHEET_PRINTEC)}" sheetId="3" r:id="rId3"/>'
        '</sheets></workbook>'
    )

    wb_rels_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        f'<Relationships xmlns="{PKG_REL_NS}">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/>'
        '<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet2.xml"/>'
        '<Relationship Id="rId3" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet3.xml"/>'
        '<Relationship Id="rId4" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>'
        '</Relationships>'
    )

    root_rels_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        f'<Relationships xmlns="{PKG_REL_NS}">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/>'
        '</Relationships>'
    )

    content_types_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="xml" ContentType="application/xml"/>'
        '<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
        '<Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
        '<Override PartName="/xl/worksheets/sheet2.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
        '<Override PartName="/xl/worksheets/sheet3.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
        '<Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>'
        '</Types>'
    )

    output_path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(output_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("[Content_Types].xml", content_types_xml)
        zf.writestr("_rels/.rels", root_rels_xml)
        zf.writestr("xl/workbook.xml", workbook_xml)
        zf.writestr("xl/_rels/workbook.xml.rels", wb_rels_xml)
        zf.writestr("xl/styles.xml", styles_xml)
        zf.writestr("xl/worksheets/sheet1.xml", build_sheet_xml(map_rows, map_widths, freeze_row=0))
        zf.writestr("xl/worksheets/sheet2.xml", build_sheet_xml(roster_rows, roster_widths, freeze_row=1))
        zf.writestr("xl/worksheets/sheet3.xml", build_sheet_xml(printec_rows, printec_widths, freeze_row=1))


# ---------------------------------------------------------------------------
# Mandatory Zero-Duplicate & 1:1 좌석표 <-> 배정명단 Invariant Verifier
# ---------------------------------------------------------------------------

def _col_to_index(cell_ref: str) -> int:
    letters = "".join(ch for ch in cell_ref if ch.isalpha()).upper()
    idx = 0
    for ch in letters:
        idx = idx * 26 + (ord(ch) - 64)
    return idx - 1


def read_xlsx_sheets(xlsx_path: Path) -> dict[str, list[list[str]]]:
    """Read all worksheets from any standard .xlsx (supports sharedStrings, inlineStr, and numeric values)."""
    with zipfile.ZipFile(xlsx_path, "r") as zf:
        names = set(zf.namelist())
        shared: list[str] = []
        if "xl/sharedStrings.xml" in names:
            ss_root = ET.fromstring(zf.read("xl/sharedStrings.xml"))
            for si in ss_root.findall(f"{{{SS_NS}}}si"):
                shared.append("".join(t.text or "" for t in si.iter(f"{{{SS_NS}}}t")))

        wb_root = ET.fromstring(zf.read("xl/workbook.xml"))
        rels_root = ET.fromstring(zf.read("xl/_rels/workbook.xml.rels"))
        rid_to_target = {
            rel.attrib["Id"]: rel.attrib["Target"]
            for rel in rels_root
            if "Id" in rel.attrib and "Target" in rel.attrib
        }

        result: dict[str, list[list[str]]] = {}
        sheets_el = wb_root.find(f"{{{SS_NS}}}sheets")
        if sheets_el is None:
            return result

        for sh in sheets_el.findall(f"{{{SS_NS}}}sheet"):
            sh_name = sh.attrib["name"]
            rid = sh.attrib[f"{{{REL_NS}}}id"]
            target = rid_to_target.get(rid, "")
            part = target.lstrip("/") if target.startswith("xl/") else f"xl/{target.lstrip('/')}"
            if part not in names:
                continue
            ws_root = ET.fromstring(zf.read(part))
            sheet_data = ws_root.find(f"{{{SS_NS}}}sheetData")
            parsed_rows: list[list[str]] = []
            if sheet_data is not None:
                for row_el in sheet_data.findall(f"{{{SS_NS}}}row"):
                    cells: dict[int, str] = {}
                    for c_el in row_el.findall(f"{{{SS_NS}}}c"):
                        c_idx = _col_to_index(c_el.attrib.get("r", "A1"))
                        c_type = c_el.attrib.get("t", "")
                        val = ""
                        if c_type == "inlineStr":
                            is_el = c_el.find(f"{{{SS_NS}}}is")
                            if is_el is not None:
                                val = "".join(t.text or "" for t in is_el.iter(f"{{{SS_NS}}}t"))
                        elif c_type == "s":
                            v_el = c_el.find(f"{{{SS_NS}}}v")
                            if v_el is not None and v_el.text is not None:
                                idx = int(v_el.text)
                                val = shared[idx] if 0 <= idx < len(shared) else ""
                        else:
                            v_el = c_el.find(f"{{{SS_NS}}}v")
                            if v_el is not None and v_el.text is not None:
                                val = v_el.text
                        cells[c_idx] = val.strip()
                    max_c = max(cells.keys(), default=-1)
                    parsed_rows.append([cells.get(i, "") for i in range(max_c + 1)])
            result[sh_name] = parsed_rows
    return result


def verify_seating_workbook(xlsx_path: Path) -> tuple[list[str], dict[str, int]]:
    """
    Enforce 5 strict seating invariants on an .xlsx workbook:
      1. Required sheets exist: 좌석표, 배정명단, 라벨출력_프린텍
      2. Zero duplicate seat codes on 배정명단, 좌석표, and 라벨출력_프린텍
      3. Zero duplicate attendee IDs (참가자ID) on 배정명단
      4. Strict 1:1 bijection between 좌석표 seat cells and 배정명단 rows (seat + name + ID match)
      5. Strict 1:1 parity between 라벨출력_프린텍 and 배정명단
    """
    errors: list[str] = []
    stats = {"map_seats": 0, "roster_rows": 0, "printec_rows": 0}

    if not xlsx_path.is_file():
        return [f"Workbook not found: {xlsx_path}"], stats

    try:
        sheets = read_xlsx_sheets(xlsx_path)
    except Exception as exc:
        return [f"Failed to read workbook '{xlsx_path}': {exc}"], stats

    for req in (SHEET_MAP, SHEET_ROSTER, SHEET_PRINTEC):
        if req not in sheets:
            errors.append(f"Missing required sheet: '{req}'")
    if errors:
        return errors, stats

    # Parse 배정명단
    roster_rows = sheets[SHEET_ROSTER]
    if len(roster_rows) < 2:
        errors.append(f"Sheet '{SHEET_ROSTER}' contains no data rows.")
        return errors, stats
    hdr = roster_rows[0]
    try:
        col_seat = hdr.index("좌석번호")
        col_id = hdr.index("참가자ID")
        col_name = hdr.index("성명")
    except ValueError as exc:
        errors.append(f"Sheet '{SHEET_ROSTER}' missing required header column: {exc}")
        return errors, stats

    roster_by_seat: dict[str, tuple[str, str]] = {}  # seat -> (id, name)
    seen_roster_ids: dict[str, str] = {}             # id -> seat
    for r_i, row in enumerate(roster_rows[1:], start=2):
        if not any(cell.strip() for cell in row):
            continue
        seat = row[col_seat].strip().upper() if col_seat < len(row) else ""
        aid = row[col_id].strip() if col_id < len(row) else ""
        name = row[col_name].strip() if col_name < len(row) else ""
        if not SEAT_CODE_RE.match(seat):
            errors.append(f"{SHEET_ROSTER} row {r_i}: invalid seat code '{seat}'")
            continue
        if not name:
            errors.append(f"{SHEET_ROSTER} row {r_i}: empty 성명 for seat '{seat}'")
            continue
        if seat in roster_by_seat:
            errors.append(f"DUPLICATE SEAT in {SHEET_ROSTER}: '{seat}' (row {r_i})")
        else:
            roster_by_seat[seat] = (aid, name)
        if aid:
            if aid in seen_roster_ids:
                errors.append(
                    f"DUPLICATE ATTENDEE ID in {SHEET_ROSTER}: '{aid}' assigned to both "
                    f"'{seen_roster_ids[aid]}' and '{seat}'"
                )
            else:
                seen_roster_ids[aid] = seat

    stats["roster_rows"] = len(roster_by_seat)

    # Parse 좌석표
    map_by_seat: dict[str, tuple[str | None, str]] = {}  # seat -> (optional_id, name)
    for r_i, row in enumerate(sheets[SHEET_MAP], start=1):
        for c_i, cell in enumerate(row, start=1):
            val = cell.strip()
            if not val or val == BLOCKED_MARKER:
                continue
            m = MAP_CELL_RE.match(val)
            if not m:
                continue
            seat = m.group(1).upper()
            name = m.group(2).strip()
            opt_id = m.group(3).strip() if m.group(3) else None
            if seat in map_by_seat:
                errors.append(f"DUPLICATE SEAT in {SHEET_MAP}: '{seat}' at row {r_i} col {c_i}")
            else:
                map_by_seat[seat] = (opt_id, name)

    stats["map_seats"] = len(map_by_seat)

    # Strict 1:1 bijection between 좌석표 and 배정명단
    only_in_roster = sorted(set(roster_by_seat.keys()) - set(map_by_seat.keys()))
    only_in_map = sorted(set(map_by_seat.keys()) - set(roster_by_seat.keys()))
    if only_in_roster:
        errors.append(f"DRIFT: {len(only_in_roster)} seat(s) in {SHEET_ROSTER} missing from {SHEET_MAP}: {only_in_roster[:10]}")
    if only_in_map:
        errors.append(f"DRIFT: {len(only_in_map)} orphan seat(s) in {SHEET_MAP} missing from {SHEET_ROSTER}: {only_in_map[:10]}")

    for seat in sorted(set(roster_by_seat.keys()) & set(map_by_seat.keys())):
        r_id, r_name = roster_by_seat[seat]
        m_id, m_name = map_by_seat[seat]
        if r_name != m_name:
            errors.append(
                f"DRIFT at seat {seat}: {SHEET_ROSTER} has '{r_name}' vs {SHEET_MAP} has '{m_name}'"
            )
        if m_id is not None and r_id and m_id != r_id:
            errors.append(
                f"DRIFT at seat {seat}: {SHEET_ROSTER} ID '{r_id}' vs {SHEET_MAP} ID '{m_id}'"
            )

    # Strict 1:1 parity with 라벨출력_프린텍
    pr_rows = sheets[SHEET_PRINTEC]
    if len(pr_rows) < 2:
        errors.append(f"Sheet '{SHEET_PRINTEC}' contains no data rows.")
    else:
        pr_hdr = pr_rows[0]
        try:
            p_seat_c = pr_hdr.index("좌석번호")
            p_name_c = pr_hdr.index("성명")
        except ValueError as exc:
            errors.append(f"Sheet '{SHEET_PRINTEC}' missing required header column: {exc}")
            return errors, stats
        printec_by_seat: dict[str, str] = {}
        for r_i, row in enumerate(pr_rows[1:], start=2):
            if not any(cell.strip() for cell in row):
                continue
            seat = row[p_seat_c].strip().upper() if p_seat_c < len(row) else ""
            name = row[p_name_c].strip() if p_name_c < len(row) else ""
            if seat in printec_by_seat:
                errors.append(f"DUPLICATE SEAT in {SHEET_PRINTEC}: '{seat}' (row {r_i})")
            else:
                printec_by_seat[seat] = name
        stats["printec_rows"] = len(printec_by_seat)

        if set(printec_by_seat.keys()) != set(roster_by_seat.keys()):
            missing_p = sorted(set(roster_by_seat.keys()) - set(printec_by_seat.keys()))
            extra_p = sorted(set(printec_by_seat.keys()) - set(roster_by_seat.keys()))
            if missing_p:
                errors.append(f"DRIFT: {SHEET_PRINTEC} missing seats: {missing_p[:10]}")
            if extra_p:
                errors.append(f"DRIFT: {SHEET_PRINTEC} extra seats: {extra_p[:10]}")
        for seat in sorted(set(printec_by_seat.keys()) & set(roster_by_seat.keys())):
            if printec_by_seat[seat] != roster_by_seat[seat][1]:
                errors.append(
                    f"DRIFT at seat {seat}: {SHEET_PRINTEC} has '{printec_by_seat[seat]}' "
                    f"vs {SHEET_ROSTER} has '{roster_by_seat[seat][1]}'"
                )

    return errors, stats


# ---------------------------------------------------------------------------
# Summit DB Sync JSON Export
# ---------------------------------------------------------------------------

def write_db_sync_json(output_path: Path, seat_to_att: dict[str, Attendee]) -> tuple[int, list[str]]:
    assignments: list[dict[str, Any]] = []
    skipped: list[str] = []
    for seat_code in sorted(seat_to_att.keys()):
        att = seat_to_att[seat_code]
        if att.attendee_id.isdigit() and int(att.attendee_id) > 0:
            assignments.append({"attendeeId": int(att.attendee_id), "seatNumber": seat_code})
        else:
            skipped.append(f"{att.attendee_id} ({att.name})")

    payload = {
        "action": "bulk_assign_seats",
        "seatAssignments": assignments,
        "skippedNonNumericIds": skipped,
    }
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return len(assignments), skipped


# ---------------------------------------------------------------------------
# CLI Entrypoint
# ---------------------------------------------------------------------------

def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Deterministic sanctuary seat allocator & zero-duplicate verifier for JLJM conferences."
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_alloc = sub.add_parser("allocate", help="Allocate seats, write 3-sheet .xlsx, and verify all invariants.")
    p_alloc.add_argument("--attendees", required=True, type=Path, help="Input CSV or JSON attendee list.")
    p_alloc.add_argument("--output", required=True, type=Path, help="Output .xlsx path.")
    p_alloc.add_argument("--layout", type=Path, default=None, help="Optional sanctuary layout JSON override.")
    p_alloc.add_argument("--db-sync-json", type=Path, default=None, help="Optional JSON output for manage-summit-attendee(bulk_assign_seats).")

    p_verify = sub.add_parser("verify", help="Verify zero-duplicate & 1:1 좌석표<->배정명단<->라벨출력 invariants.")
    p_verify.add_argument("--xlsx", required=True, type=Path, help="Path to seating .xlsx workbook.")

    args = parser.parse_args(argv)

    try:
        if args.command == "allocate":
            layout = load_layout(args.layout)
            attendees = load_attendees(args.attendees)
            seat_to_att, warnings = allocate_seats(attendees, layout)
            write_seating_xlsx(args.output, layout, seat_to_att)

            errors, stats = verify_seating_workbook(args.output)
            if errors:
                print("INVARIANT CHECK: FAIL", file=sys.stderr)
                for err in errors:
                    print(f"  - {err}", file=sys.stderr)
                return 1

            print(f"ALLOCATED: {len(seat_to_att)} attendees -> {args.output}")
            print(
                f"INVARIANT CHECK: PASS (좌석표={stats['map_seats']}, "
                f"배정명단={stats['roster_rows']}, 라벨출력_프린텍={stats['printec_rows']}, 0 duplicates, 0 drift)"
            )
            for w in warnings:
                print(f"WARNING: {w}")

            if args.db_sync_json:
                n_sync, skipped = write_db_sync_json(args.db_sync_json, seat_to_att)
                print(f"DB SYNC JSON: {args.db_sync_json} ({n_sync} numeric IDs ready, {len(skipped)} non-numeric skipped)")
            return 0

        if args.command == "verify":
            errors, stats = verify_seating_workbook(args.xlsx)
            if errors:
                print("INVARIANT CHECK: FAIL", file=sys.stderr)
                for err in errors:
                    print(f"  - {err}", file=sys.stderr)
                return 1
            print(
                f"INVARIANT CHECK: PASS ({args.xlsx} | 좌석표={stats['map_seats']}, "
                f"배정명단={stats['roster_rows']}, 라벨출력_프린텍={stats['printec_rows']})"
            )
            return 0

    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
