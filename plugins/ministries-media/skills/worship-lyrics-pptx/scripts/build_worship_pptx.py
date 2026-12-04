#!/usr/bin/env python3
"""Build and verify OpenOffice-safe 16:9 worship lyrics PPTX decks.

Supports two backends:
- `pptx`: uses `python-pptx` if installed, explicitly serializing srgbClr + East Asian font tags.
- `ooxml`: zero-dependency pure-stdlib OOXML ZIP generator (works everywhere without pip).

Both backends enforce:
1. 16:9 widescreen canvas (13.333 in x 7.5 in = 12,192,000 x 6,858,000 EMUs).
2. Explicit `<p:bg><p:bgPr><a:solidFill><a:srgbClr val="..."/>` on EVERY slide.
3. Explicit `<a:solidFill><a:srgbClr val="..."/>` and `<a:latin>/<a:ea>/<a:cs>` on EVERY text run
   so OpenOffice Impress NEVER renders invisible black-on-black text.
4. Automatic post-build XML verification (`--verify`).

Usage:
    python3 scripts/build_worship_pptx.py spec.json output.pptx [--theme black|white] [--position top|center]
    python3 scripts/build_worship_pptx.py --verify existing.pptx
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import sys
import xml.etree.ElementTree as ET
import zipfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from xml.sax.saxutils import escape

# 16:9 Widescreen PowerPoint standard (13.3333 in x 7.5 in in EMUs: 914400 EMUs = 1 inch)
SLIDE_WIDTH_EMU = 12_192_000
SLIDE_HEIGHT_EMU = 6_858_000
EMU_PER_INCH = 914_400

# Margins and layout boxes (in inches, converted to EMUs)
MARGIN_X_IN = 0.70
CONTENT_WIDTH_IN = 13.3333 - (MARGIN_X_IN * 2)  # 11.9333 in

THEMES: dict[str, dict[str, str]] = {
    "black": {
        "bg": "000000",
        "fg": "FFFFFF",
        "accent": "D8B66A",
        "muted": "BFBFBF",
    },
    "white": {
        "bg": "FFFFFF",
        "fg": "111111",
        "accent": "6B5D4F",
        "muted": "555555",
    },
}

DEFAULT_FONT = "Noto Sans KR"

# OOXML namespaces
NS_A = "http://schemas.openxmlformats.org/drawingml/2006/main"
NS_R = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
NS_P = "http://schemas.openxmlformats.org/presentationml/2006/main"
NS_REL = "http://schemas.openxmlformats.org/package/2006/relationships"
NS_CT = "http://schemas.openxmlformats.org/package/2006/content-types"


def inches(val: float) -> int:
    """Convert inches to OOXML EMUs."""
    return int(round(val * EMU_PER_INCH))


def pt_to_hundredths(pt: int) -> int:
    """Convert point size to DrawingML hundredths of a point (e.g., 54pt -> 5400)."""
    return int(pt * 100)


def choose_lyric_font_pt(lines: list[str]) -> int:
    """Scale lyric font down gently for long lines so text never clips on 16:9 screens."""
    if not lines:
        return 54
    max_len = max(len(line.strip()) for line in lines)
    line_count = len(lines)
    if line_count >= 4 or max_len > 28:
        return 38
    if line_count == 3 or max_len > 22:
        return 44
    if max_len > 17:
        return 48
    return 54


def choose_scripture_font_pt(lines: list[str]) -> int:
    """Scale scripture body font based on line count and length."""
    if not lines:
        return 40
    total_chars = sum(len(line.strip()) for line in lines)
    if len(lines) >= 5 or total_chars > 140:
        return 32
    if len(lines) >= 4 or total_chars > 95:
        return 36
    return 40


@dataclass
class TextBoxSpec:
    x_in: float
    y_in: float
    w_in: float
    h_in: float
    lines: list[str]
    font_pt: int
    color_hex: str
    bold: bool = True
    align: str = "ctr"  # DrawingML: l, ctr, r
    v_anchor: str = "t"  # DrawingML: t, ctr, b
    line_spacing_pct: int = 128000  # 128% line height for crisp Korean descenders/ascenders


@dataclass
class SlidePlan:
    kind: str  # title | lyrics | scripture | declaration | blank
    label: str
    bg_hex: str
    boxes: list[TextBoxSpec]


def normalize_lines(raw: Any) -> list[str]:
    """Accept a string (splitting on newlines) or a list of strings."""
    if raw is None:
        return []
    if isinstance(raw, str):
        return [ln.strip() for ln in raw.splitlines() if ln.strip()]
    if isinstance(raw, list):
        out: list[str] = []
        for entry in raw:
            for ln in str(entry).splitlines():
                cleaned = ln.strip()
                if cleaned:
                    out.append(cleaned)
        return out
    raise ValueError(f"Expected string or list of strings for slide lines, got {type(raw).__name__}")


def build_slide_plans(
    spec: dict[str, Any],
    theme_override: str | None = None,
    position_override: str | None = None,
) -> tuple[str, str, list[SlidePlan]]:
    """Expand high-level worship JSON spec into positioned SlidePlan objects."""
    theme_name = (theme_override or spec.get("theme") or "black").strip().lower()
    if theme_name not in THEMES:
        raise ValueError(f"Invalid theme '{theme_name}'. Choose from: {', '.join(THEMES)}")
    palette = THEMES[theme_name]

    default_pos = "top" if theme_name == "black" else "center"
    position = (position_override or spec.get("position") or default_pos).strip().lower()
    if position not in ("top", "center"):
        raise ValueError(f"Invalid position '{position}'. Choose 'top' or 'center'.")

    font_name = str(spec.get("font") or DEFAULT_FONT).strip() or DEFAULT_FONT
    deck_title = str(spec.get("title") or "찬양 콘티").strip()
    insert_blank = bool(spec.get("insert_blank_between_songs", True))

    raw_items = spec.get("items")
    raw_slides = spec.get("slides")
    if raw_items is None and raw_slides is None:
        raise ValueError("JSON spec must contain either 'items' or 'slides'.")

    plans: list[SlidePlan] = []

    def make_title_slide(title: str, subtitle: str = "") -> SlidePlan:
        boxes = [
            TextBoxSpec(
                x_in=MARGIN_X_IN,
                y_in=2.35 if subtitle else 2.75,
                w_in=CONTENT_WIDTH_IN,
                h_in=1.50,
                lines=[title],
                font_pt=56 if len(title) <= 18 else 46,
                color_hex=palette["fg"],
                bold=True,
                align="ctr",
                v_anchor="ctr",
            )
        ]
        if subtitle:
            boxes.append(
                TextBoxSpec(
                    x_in=MARGIN_X_IN,
                    y_in=4.00,
                    w_in=CONTENT_WIDTH_IN,
                    h_in=0.90,
                    lines=[subtitle],
                    font_pt=28,
                    color_hex=palette["accent"],
                    bold=True,
                    align="ctr",
                    v_anchor="t",
                )
            )
        return SlidePlan(kind="title", label=f"[제목] {title}", bg_hex=palette["bg"], boxes=boxes)

    def make_lyric_slide(lines: list[str], song_label: str = "") -> SlidePlan:
        if position == "top":
            y_in, h_in, v_anchor = 0.65, 2.90, "t"
        else:
            y_in, h_in, v_anchor = 1.60, 4.30, "ctr"
        font_pt = choose_lyric_font_pt(lines)
        boxes = [
            TextBoxSpec(
                x_in=MARGIN_X_IN,
                y_in=y_in,
                w_in=CONTENT_WIDTH_IN,
                h_in=h_in,
                lines=lines,
                font_pt=font_pt,
                color_hex=palette["fg"],
                bold=True,
                align="ctr",
                v_anchor=v_anchor,
            )
        ]
        preview = " / ".join(lines)[:40]
        label = f"{song_label}: {preview}" if song_label else preview
        return SlidePlan(kind="lyrics", label=label, bg_hex=palette["bg"], boxes=boxes)

    def make_scripture_slide(reference: str, lines: list[str]) -> SlidePlan:
        y_ref = 0.65 if position == "top" else 1.25
        y_body = 1.55 if position == "top" else 2.20
        h_body = 5.20 if position == "top" else 4.40
        boxes = [
            TextBoxSpec(
                x_in=MARGIN_X_IN,
                y_in=y_ref,
                w_in=CONTENT_WIDTH_IN,
                h_in=0.75,
                lines=[reference],
                font_pt=32,
                color_hex=palette["accent"],
                bold=True,
                align="ctr",
                v_anchor="t",
            ),
            TextBoxSpec(
                x_in=MARGIN_X_IN,
                y_in=y_body,
                w_in=CONTENT_WIDTH_IN,
                h_in=h_body,
                lines=lines,
                font_pt=choose_scripture_font_pt(lines),
                color_hex=palette["fg"],
                bold=True,
                align="ctr",
                v_anchor="t" if position == "top" else "ctr",
                line_spacing_pct=135000,
            ),
        ]
        return SlidePlan(kind="scripture", label=f"[말씀] {reference}", bg_hex=palette["bg"], boxes=boxes)

    def make_declaration_slide(header: str, lines: list[str]) -> SlidePlan:
        boxes: list[TextBoxSpec] = []
        if header:
            y_hdr = 0.60 if position == "top" else 1.25
            boxes.append(
                TextBoxSpec(
                    x_in=MARGIN_X_IN,
                    y_in=y_hdr,
                    w_in=CONTENT_WIDTH_IN,
                    h_in=0.70,
                    lines=[header],
                    font_pt=30,
                    color_hex=palette["accent"],
                    bold=True,
                    align="ctr",
                    v_anchor="t",
                )
            )
            y_body = 1.45 if position == "top" else 2.15
            h_body = 5.20 if position == "top" else 4.30
        else:
            y_body = 0.70 if position == "top" else 1.50
            h_body = 5.80 if position == "top" else 4.50
        boxes.append(
            TextBoxSpec(
                x_in=MARGIN_X_IN,
                y_in=y_body,
                w_in=CONTENT_WIDTH_IN,
                h_in=h_body,
                lines=lines,
                font_pt=min(46, choose_lyric_font_pt(lines)),
                color_hex=palette["fg"],
                bold=True,
                align="ctr",
                v_anchor="t" if position == "top" else "ctr",
                line_spacing_pct=132000,
            )
        )
        return SlidePlan(
            kind="declaration",
            label=f"[선포] {header or lines[0][:24]}",
            bg_hex=palette["bg"],
            boxes=boxes,
        )

    def make_blank_slide() -> SlidePlan:
        return SlidePlan(kind="blank", label="[빈 슬라이드]", bg_hex=palette["bg"], boxes=[])

    if raw_items is not None:
        if not isinstance(raw_items, list) or not raw_items:
            raise ValueError("'items' must be a non-empty list.")
        for idx, item in enumerate(raw_items):
            kind = str(item.get("type", "song")).strip().lower()
            if kind == "song":
                title = str(item.get("title") or f"찬양 {idx + 1}").strip()
                subtitle = str(item.get("subtitle") or "").strip()
                if item.get("include_title_slide", True):
                    plans.append(make_title_slide(title, subtitle))
                song_slides = item.get("slides") or []
                if not song_slides:
                    raise ValueError(f"Song '{title}' must include a non-empty 'slides' list.")
                for s_entry in song_slides:
                    lines = normalize_lines(s_entry)
                    if not lines:
                        raise ValueError(f"Empty lyric slide inside song '{title}'.")
                    plans.append(make_lyric_slide(lines, song_label=title))
                # Insert clean blank transition after song if another non-blank item follows
                has_next = idx < len(raw_items) - 1
                next_is_blank = has_next and str(raw_items[idx + 1].get("type", "")).lower() == "blank"
                if insert_blank and has_next and not next_is_blank:
                    plans.append(make_blank_slide())
            elif kind == "scripture":
                ref = str(item.get("reference") or "").strip()
                if not ref:
                    raise ValueError(f"Scripture item #{idx + 1} requires 'reference'.")
                pages = item.get("slides")
                if pages is not None:
                    for page in pages:
                        lines = normalize_lines(page)
                        if lines:
                            plans.append(make_scripture_slide(ref, lines))
                else:
                    lines = normalize_lines(item.get("lines") or item.get("text"))
                    if not lines:
                        raise ValueError(f"Scripture '{ref}' requires 'lines' or 'text'.")
                    plans.append(make_scripture_slide(ref, lines))
            elif kind == "declaration":
                header = str(item.get("header") or item.get("title") or "").strip()
                lines = normalize_lines(item.get("lines") or item.get("text"))
                if not lines:
                    raise ValueError(f"Declaration item #{idx + 1} requires 'lines' or 'text'.")
                plans.append(make_declaration_slide(header, lines))
            elif kind == "blank":
                plans.append(make_blank_slide())
            elif kind == "title":
                title = str(item.get("title") or "").strip()
                if not title:
                    raise ValueError(f"Title item #{idx + 1} requires 'title'.")
                plans.append(make_title_slide(title, str(item.get("subtitle") or "").strip()))
            else:
                raise ValueError(f"Unsupported item type '{kind}' at index {idx}.")
    else:
        if not isinstance(raw_slides, list) or not raw_slides:
            raise ValueError("'slides' must be a non-empty list.")
        for idx, s in enumerate(raw_slides):
            kind = str(s.get("type", "lyrics")).strip().lower()
            if kind == "title":
                plans.append(make_title_slide(str(s.get("title", "")).strip(), str(s.get("subtitle", "")).strip()))
            elif kind == "lyrics":
                lines = normalize_lines(s.get("lines") or s.get("text"))
                if not lines:
                    raise ValueError(f"Slide #{idx + 1} has empty lyrics.")
                plans.append(make_lyric_slide(lines))
            elif kind == "scripture":
                ref = str(s.get("reference", "")).strip()
                lines = normalize_lines(s.get("lines") or s.get("text"))
                if not ref or not lines:
                    raise ValueError(f"Scripture slide #{idx + 1} requires 'reference' and 'lines'.")
                plans.append(make_scripture_slide(ref, lines))
            elif kind == "declaration":
                lines = normalize_lines(s.get("lines") or s.get("text"))
                if not lines:
                    raise ValueError(f"Declaration slide #{idx + 1} requires 'lines'.")
                plans.append(make_declaration_slide(str(s.get("header", "")).strip(), lines))
            elif kind == "blank":
                plans.append(make_blank_slide())
            else:
                raise ValueError(f"Unsupported slide type '{kind}' at index {idx}.")

    if not plans:
        raise ValueError("No slides were generated from the input spec.")
    return deck_title, font_name, plans


# ---------------------------------------------------------------------------
# Pure-stdlib OOXML generator (zero external dependencies)
# ---------------------------------------------------------------------------


def _xml_rpr(tag: str, font_name: str, font_pt: int, color_hex: str, bold: bool) -> str:
    sz = pt_to_hundredths(font_pt)
    b_attr = ' b="1"' if bold else ' b="0"'
    f_esc = escape(font_name)
    return (
        f'<{tag} lang="ko-KR" sz="{sz}"{b_attr} dirty="0">'
        f'<a:solidFill><a:srgbClr val="{color_hex}"/></a:solidFill>'
        f'<a:latin typeface="{f_esc}"/>'
        f'<a:ea typeface="{f_esc}"/>'
        f'<a:cs typeface="{f_esc}"/>'
        f"</{tag}>"
    )


def _build_slide_xml(plan: SlidePlan, font_name: str) -> str:
    shapes_xml: list[str] = []
    for idx, box in enumerate(plan.boxes, start=2):
        paragraphs: list[str] = []
        for line in box.lines:
            rpr = _xml_rpr("a:rPr", font_name, box.font_pt, box.color_hex, box.bold)
            def_rpr = _xml_rpr("a:defRPr", font_name, box.font_pt, box.color_hex, box.bold)
            end_rpr = _xml_rpr("a:endParaRPr", font_name, box.font_pt, box.color_hex, box.bold)
            paragraphs.append(
                "<a:p>"
                f'<a:pPr algn="{box.align}">'
                f'<a:lnSpc><a:spcPct val="{box.line_spacing_pct}"/></a:lnSpc>'
                f"{def_rpr}"
                "</a:pPr>"
                f"<a:r>{rpr}<a:t>{escape(line)}</a:t></a:r>"
                f"{end_rpr}"
                "</a:p>"
            )
        shapes_xml.append(
            "<p:sp>"
            "<p:nvSpPr>"
            f'<p:cNvPr id="{idx}" name="TextBox {idx - 1}"/>'
            '<p:cNvSpPr txBox="1"/>'
            "<p:nvPr/>"
            "</p:nvSpPr>"
            "<p:spPr>"
            "<a:xfrm>"
            f'<a:off x="{inches(box.x_in)}" y="{inches(box.y_in)}"/>'
            f'<a:ext cx="{inches(box.w_in)}" cy="{inches(box.h_in)}"/>'
            "</a:xfrm>"
            '<a:prstGeom prst="rect"><a:avLst/></a:prstGeom>'
            "<a:noFill/>"
            "</p:spPr>"
            "<p:txBody>"
            f'<a:bodyPr wrap="square" rtlCol="0" anchor="{box.v_anchor}" lIns="45720" rIns="45720" tIns="22860" bIns="22860"/>'
            "<a:lstStyle/>"
            f'{"".join(paragraphs)}'
            "</p:txBody>"
            "</p:sp>"
        )

    return (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
        f'<p:sld xmlns:a="{NS_A}" xmlns:r="{NS_R}" xmlns:p="{NS_P}">'
        "<p:cSld>"
        "<p:bg><p:bgPr>"
        f'<a:solidFill><a:srgbClr val="{plan.bg_hex}"/></a:solidFill>'
        "<a:effectLst/>"
        "</p:bgPr></p:bg>"
        "<p:spTree>"
        "<p:nvGrpSpPr>"
        '<p:cNvPr id="1" name=""/>'
        "<p:cNvGrpSpPr/>"
        "<p:nvPr/>"
        "</p:nvGrpSpPr>"
        "<p:grpSpPr>"
        "<a:xfrm>"
        '<a:off x="0" y="0"/><a:ext cx="0" cy="0"/>'
        '<a:chOff x="0" y="0"/><a:chExt cx="0" cy="0"/>'
        "</a:xfrm>"
        "</p:grpSpPr>"
        f'{"".join(shapes_xml)}'
        "</p:spTree>"
        "</p:cSld>"
        '<p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr>'
        "</p:sld>"
    )


def _write_ooxml_pptx(out_path: Path, deck_title: str, font_name: str, plans: list[SlidePlan]) -> None:
    now_iso = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    slide_count = len(plans)
    master_bg = plans[0].bg_hex
    f_esc = escape(font_name)

    slide_ct_overrides = "".join(
        f'<Override PartName="/ppt/slides/slide{i}.xml" '
        'ContentType="application/vnd.openxmlformats-officedocument.presentationml.slide+xml"/>'
        for i in range(1, slide_count + 1)
    )
    content_types = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
        f'<Types xmlns="{NS_CT}">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="xml" ContentType="application/xml"/>'
        '<Override PartName="/ppt/presentation.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.presentation.main+xml"/>'
        '<Override PartName="/ppt/slideMasters/slideMaster1.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slideMaster+xml"/>'
        '<Override PartName="/ppt/slideLayouts/slideLayout1.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slideLayout+xml"/>'
        '<Override PartName="/ppt/theme/theme1.xml" ContentType="application/vnd.openxmlformats-officedocument.theme+xml"/>'
        '<Override PartName="/ppt/presProps.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.presProps+xml"/>'
        '<Override PartName="/ppt/viewProps.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.viewProps+xml"/>'
        '<Override PartName="/ppt/tableStyles.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.tableStyles+xml"/>'
        '<Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/>'
        '<Override PartName="/docProps/app.xml" ContentType="application/vnd.openxmlformats-officedocument.extended-properties+xml"/>'
        f"{slide_ct_overrides}"
        "</Types>"
    )

    root_rels = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
        f'<Relationships xmlns="{NS_REL}">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="ppt/presentation.xml"/>'
        '<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties" Target="docProps/core.xml"/>'
        '<Relationship Id="rId3" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/extended-properties" Target="docProps/app.xml"/>'
        "</Relationships>"
    )

    sld_id_entries = "".join(
        f'<p:sldId id="{255 + i}" r:id="rId{5 + i}"/>' for i in range(1, slide_count + 1)
    )
    presentation_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
        f'<p:presentation xmlns:a="{NS_A}" xmlns:r="{NS_R}" xmlns:p="{NS_P}" saveSubsetFonts="1">'
        '<p:sldMasterIdLst><p:sldMasterId id="2147483648" r:id="rId1"/></p:sldMasterIdLst>'
        f"<p:sldIdLst>{sld_id_entries}</p:sldIdLst>"
        f'<p:sldSz cx="{SLIDE_WIDTH_EMU}" cy="{SLIDE_HEIGHT_EMU}"/>'
        '<p:notesSz cx="6858000" cy="9144000"/>'
        "</p:presentation>"
    )

    slide_rels_entries = "".join(
        f'<Relationship Id="rId{5 + i}" '
        'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slide" '
        f'Target="slides/slide{i}.xml"/>'
        for i in range(1, slide_count + 1)
    )
    presentation_rels = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
        f'<Relationships xmlns="{NS_REL}">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slideMaster" Target="slideMasters/slideMaster1.xml"/>'
        '<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/presProps" Target="presProps.xml"/>'
        '<Relationship Id="rId3" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/viewProps" Target="viewProps.xml"/>'
        '<Relationship Id="rId4" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/theme" Target="theme/theme1.xml"/>'
        '<Relationship Id="rId5" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/tableStyles" Target="tableStyles.xml"/>'
        f"{slide_rels_entries}"
        "</Relationships>"
    )

    slide_master_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
        f'<p:sldMaster xmlns:a="{NS_A}" xmlns:r="{NS_R}" xmlns:p="{NS_P}">'
        "<p:cSld>"
        f'<p:bg><p:bgPr><a:solidFill><a:srgbClr val="{master_bg}"/></a:solidFill><a:effectLst/></p:bgPr></p:bg>'
        "<p:spTree>"
        '<p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr>'
        '<p:grpSpPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="0" cy="0"/><a:chOff x="0" y="0"/><a:chExt cx="0" cy="0"/></a:xfrm></p:grpSpPr>'
        "</p:spTree>"
        "</p:cSld>"
        '<p:clrMap bg1="lt1" tx1="dk1" bg2="lt2" tx2="dk2" accent1="accent1" accent2="accent2" accent3="accent3" accent4="accent4" accent5="accent5" accent6="accent6" hlink="hlink" folHlink="folHlink"/>'
        '<p:sldLayoutIdLst><p:sldLayoutId id="2147483649" r:id="rId1"/></p:sldLayoutIdLst>'
        "</p:sldMaster>"
    )

    slide_master_rels = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
        f'<Relationships xmlns="{NS_REL}">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slideLayout" Target="../slideLayouts/slideLayout1.xml"/>'
        '<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/theme" Target="../theme/theme1.xml"/>'
        "</Relationships>"
    )

    slide_layout_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
        f'<p:sldLayout xmlns:a="{NS_A}" xmlns:r="{NS_R}" xmlns:p="{NS_P}" type="blank" preserve="1">'
        '<p:cSld name="Blank">'
        "<p:spTree>"
        '<p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr>'
        '<p:grpSpPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="0" cy="0"/><a:chOff x="0" y="0"/><a:chExt cx="0" cy="0"/></a:xfrm></p:grpSpPr>'
        "</p:spTree>"
        "</p:cSld>"
        '<p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr>'
        "</p:sldLayout>"
    )

    slide_layout_rels = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
        f'<Relationships xmlns="{NS_REL}">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slideMaster" Target="../slideMasters/slideMaster1.xml"/>'
        "</Relationships>"
    )

    theme_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
        f'<a:theme xmlns:a="{NS_A}" name="JLJM Worship">'
        "<a:themeElements>"
        '<a:clrScheme name="JLJM Worship">'
        '<a:dk1><a:srgbClr val="000000"/></a:dk1>'
        '<a:lt1><a:srgbClr val="FFFFFF"/></a:lt1>'
        '<a:dk2><a:srgbClr val="1A1510"/></a:dk2>'
        '<a:lt2><a:srgbClr val="FDFAF6"/></a:lt2>'
        '<a:accent1><a:srgbClr val="D8B66A"/></a:accent1>'
        '<a:accent2><a:srgbClr val="B91C1C"/></a:accent2>'
        '<a:accent3><a:srgbClr val="6B5D4F"/></a:accent3>'
        '<a:accent4><a:srgbClr val="B8985A"/></a:accent4>'
        '<a:accent5><a:srgbClr val="44403C"/></a:accent5>'
        '<a:accent6><a:srgbClr val="78716C"/></a:accent6>'
        '<a:hlink><a:srgbClr val="2563EB"/></a:hlink>'
        '<a:folHlink><a:srgbClr val="6D28D9"/></a:folHlink>'
        "</a:clrScheme>"
        '<a:fontScheme name="JLJM Korean">'
        f'<a:majorFont><a:latin typeface="{f_esc}"/><a:ea typeface="{f_esc}"/><a:cs typeface="{f_esc}"/></a:majorFont>'
        f'<a:minorFont><a:latin typeface="{f_esc}"/><a:ea typeface="{f_esc}"/><a:cs typeface="{f_esc}"/></a:minorFont>'
        "</a:fontScheme>"
        '<a:fmtScheme name="JLJM Format">'
        "<a:fillStyleLst>"
        '<a:solidFill><a:schemeClr val="phClr"/></a:solidFill>'
        '<a:solidFill><a:schemeClr val="phClr"/></a:solidFill>'
        '<a:solidFill><a:schemeClr val="phClr"/></a:solidFill>'
        "</a:fillStyleLst>"
        "<a:lnStyleLst>"
        '<a:ln w="9525"><a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:ln>'
        '<a:ln w="19050"><a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:ln>'
        '<a:ln w="28575"><a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:ln>'
        "</a:lnStyleLst>"
        "<a:effectStyleLst>"
        "<a:effectStyle><a:effectLst/></a:effectStyle>"
        "<a:effectStyle><a:effectLst/></a:effectStyle>"
        "<a:effectStyle><a:effectLst/></a:effectStyle>"
        "</a:effectStyleLst>"
        "<a:bgFillStyleLst>"
        '<a:solidFill><a:schemeClr val="phClr"/></a:solidFill>'
        '<a:solidFill><a:schemeClr val="phClr"/></a:solidFill>'
        '<a:solidFill><a:schemeClr val="phClr"/></a:solidFill>'
        "</a:bgFillStyleLst>"
        "</a:fmtScheme>"
        "</a:themeElements>"
        "<a:objectDefaults/>"
        "<a:extraClrSchemeLst/>"
        "</a:theme>"
    )

    pres_props_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
        f'<p:presentationPr xmlns:a="{NS_A}" xmlns:r="{NS_R}" xmlns:p="{NS_P}"/>'
    )
    view_props_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
        f'<p:viewPr xmlns:a="{NS_A}" xmlns:r="{NS_R}" xmlns:p="{NS_P}">'
        '<p:normalViewPr><p:restoredLeft sz="15620"/><p:restoredTop sz="94660"/></p:normalViewPr>'
        "<p:slideViewPr><p:cSldViewPr><p:cViewPr varScale=\"1\"><p:scale><a:sx n=\"100\" d=\"100\"/><a:sy n=\"100\" d=\"100\"/></p:scale><p:origin x=\"0\" y=\"0\"/></p:cViewPr></p:cSldViewPr></p:slideViewPr>"
        "</p:viewPr>"
    )
    table_styles_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
        f'<a:tblStyleLst xmlns:a="{NS_A}" def="{{5C22544A-7EE6-4342-B048-85BDC9FD1C3A}}"/>'
    )
    core_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
        '<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" '
        'xmlns:dc="http://purl.org/dc/elements/1.1/" '
        'xmlns:dcterms="http://purl.org/dc/terms/" '
        'xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">'
        f"<dc:title>{escape(deck_title)}</dc:title>"
        "<dc:creator>Just Like Jesus Ministries</dc:creator>"
        f'<dcterms:created xsi:type="dcterms:W3CDTF">{now_iso}</dcterms:created>'
        f'<dcterms:modified xsi:type="dcterms:W3CDTF">{now_iso}</dcterms:modified>'
        "</cp:coreProperties>"
    )
    app_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
        '<Properties xmlns="http://schemas.openxmlformats.org/officeDocument/2006/extended-properties">'
        "<Application>JLJM Worship PPTX Builder</Application>"
        f"<Slides>{slide_count}</Slides>"
        "<PresentationFormat>On-screen Show (16:9)</PresentationFormat>"
        "</Properties>"
    )
    single_slide_rels = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
        f'<Relationships xmlns="{NS_REL}">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slideLayout" Target="../slideLayouts/slideLayout1.xml"/>'
        "</Relationships>"
    )

    out_path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("[Content_Types].xml", content_types)
        zf.writestr("_rels/.rels", root_rels)
        zf.writestr("ppt/presentation.xml", presentation_xml)
        zf.writestr("ppt/_rels/presentation.xml.rels", presentation_rels)
        zf.writestr("ppt/slideMasters/slideMaster1.xml", slide_master_xml)
        zf.writestr("ppt/slideMasters/_rels/slideMaster1.xml.rels", slide_master_rels)
        zf.writestr("ppt/slideLayouts/slideLayout1.xml", slide_layout_xml)
        zf.writestr("ppt/slideLayouts/_rels/slideLayout1.xml.rels", slide_layout_rels)
        zf.writestr("ppt/theme/theme1.xml", theme_xml)
        zf.writestr("ppt/presProps.xml", pres_props_xml)
        zf.writestr("ppt/viewProps.xml", view_props_xml)
        zf.writestr("ppt/tableStyles.xml", table_styles_xml)
        zf.writestr("docProps/core.xml", core_xml)
        zf.writestr("docProps/app.xml", app_xml)
        for i, plan in enumerate(plans, start=1):
            zf.writestr(f"ppt/slides/slide{i}.xml", _build_slide_xml(plan, font_name))
            zf.writestr(f"ppt/slides/_rels/slide{i}.xml.rels", single_slide_rels)


# ---------------------------------------------------------------------------
# Optional python-pptx backend (with identical OpenOffice XML guarantees)
# ---------------------------------------------------------------------------


def _write_python_pptx(out_path: Path, deck_title: str, font_name: str, plans: list[SlidePlan]) -> None:
    from pptx import Presentation  # type: ignore[import-not-found]
    from pptx.dml.color import RGBColor  # type: ignore[import-not-found]
    from pptx.enum.text import MSO_ANCHOR, PP_ALIGN  # type: ignore[import-not-found]
    from pptx.oxml.ns import qn  # type: ignore[import-not-found]
    from pptx.oxml.xmlchemy import OxmlElement  # type: ignore[import-not-found]
    from pptx.util import Inches, Pt  # type: ignore[import-not-found]

    align_map = {"l": PP_ALIGN.LEFT, "ctr": PP_ALIGN.CENTER, "r": PP_ALIGN.RIGHT}
    anchor_map = {"t": MSO_ANCHOR.TOP, "ctr": MSO_ANCHOR.MIDDLE, "b": MSO_ANCHOR.BOTTOM}

    prs = Presentation()
    prs.slide_width = Inches(13.3333)
    prs.slide_height = Inches(7.5)
    prs.core_properties.title = deck_title
    blank_layout = prs.slide_layouts[6]

    for plan in plans:
        slide = prs.slides.add_slide(blank_layout)
        bg = slide.background
        fill = bg.fill
        fill.solid()
        fill.fore_color.rgb = RGBColor.from_string(plan.bg_hex)

        for box in plan.boxes:
            tb = slide.shapes.add_textbox(Inches(box.x_in), Inches(box.y_in), Inches(box.w_in), Inches(box.h_in))
            tf = tb.text_frame
            tf.word_wrap = True
            tf.vertical_anchor = anchor_map[box.v_anchor]

            for p_idx, line in enumerate(box.lines):
                p = tf.paragraphs[0] if p_idx == 0 else tf.add_paragraph()
                p.alignment = align_map[box.align]
                p.line_spacing = box.line_spacing_pct / 100_000.0
                run = p.add_run()
                run.text = line
                run.font.name = font_name
                run.font.size = Pt(box.font_pt)
                run.font.bold = box.bold
                run.font.color.rgb = RGBColor.from_string(box.color_hex)

                # Belt-and-suspenders for OpenOffice: explicit East Asian font + lang on <a:rPr>
                rpr = run._r.get_or_add_rPr()
                rpr.set("lang", "ko-KR")
                for tag in ("a:ea", "a:cs"):
                    if rpr.find(qn(tag)) is None:
                        el = OxmlElement(tag)
                        el.set("typeface", font_name)
                        rpr.append(el)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    prs.save(str(out_path))


# ---------------------------------------------------------------------------
# OpenOffice OOXML Verifier
# ---------------------------------------------------------------------------


def verify_pptx(pptx_path: Path) -> tuple[bool, list[str], dict[str, Any]]:
    """Verify ZIP structure, 16:9 size, explicit slide bg, and explicit run srgbClr."""
    errors: list[str] = []
    stats: dict[str, Any] = {
        "slides": 0,
        "runs": 0,
        "bg_colors": set(),
        "run_colors": set(),
        "width_emu": None,
        "height_emu": None,
    }

    if not pptx_path.exists():
        return False, [f"File not found: {pptx_path}"], stats

    try:
        zf = zipfile.ZipFile(pptx_path, "r")
    except zipfile.BadZipFile as exc:
        return False, [f"Invalid PPTX ZIP archive: {exc}"], stats

    with zf:
        names = set(zf.namelist())
        required_parts = {
            "[Content_Types].xml",
            "_rels/.rels",
            "ppt/presentation.xml",
            "ppt/_rels/presentation.xml.rels",
        }
        missing = sorted(required_parts - names)
        if missing:
            errors.append(f"Missing required OOXML parts: {', '.join(missing)}")

        # Parse presentation.xml for 16:9 slide dimensions
        if "ppt/presentation.xml" in names:
            try:
                pres_root = ET.fromstring(zf.read("ppt/presentation.xml"))
                sld_sz = pres_root.find(f"{{{NS_P}}}sldSz")
                if sld_sz is None:
                    errors.append("ppt/presentation.xml missing <p:sldSz>.")
                else:
                    cx = int(sld_sz.attrib.get("cx", "0"))
                    cy = int(sld_sz.attrib.get("cy", "0"))
                    stats["width_emu"] = cx
                    stats["height_emu"] = cy
                    ratio = cx / cy if cy else 0.0
                    if abs(ratio - (16 / 9)) > 0.02:
                        errors.append(f"Slide aspect ratio {ratio:.3f} is not 16:9 ({cx}x{cy}).")
            except ET.ParseError as exc:
                errors.append(f"XML parse error in ppt/presentation.xml: {exc}")

        slide_files = sorted(
            [n for n in names if n.startswith("ppt/slides/slide") and n.endswith(".xml")],
            key=lambda s: int("".join(ch for ch in Path(s).stem if ch.isdigit()) or "0"),
        )
        stats["slides"] = len(slide_files)
        if not slide_files:
            errors.append("PPTX contains zero slides.")

        for sf in slide_files:
            try:
                root = ET.fromstring(zf.read(sf))
            except ET.ParseError as exc:
                errors.append(f"XML parse error in {sf}: {exc}")
                continue

            # 1. Verify explicit slide background srgbClr
            bg_clr_el = root.find(f".//{{{NS_P}}}bg/{{{NS_P}}}bgPr/{{{NS_A}}}solidFill/{{{NS_A}}}srgbClr")
            bg_val = bg_clr_el.attrib.get("val", "").upper() if bg_clr_el is not None else ""
            if not bg_val:
                errors.append(f"{sf}: missing explicit <p:bg><p:bgPr><a:solidFill><a:srgbClr val='...'/>")
            else:
                stats["bg_colors"].add(bg_val)

            # 2. Verify EVERY text run has explicit <a:rPr><a:solidFill><a:srgbClr val='...'/>
            for r_idx, run_el in enumerate(root.findall(f".//{{{NS_A}}}r"), start=1):
                stats["runs"] += 1
                rpr = run_el.find(f"{{{NS_A}}}rPr")
                clr_el = (
                    rpr.find(f"{{{NS_A}}}solidFill/{{{NS_A}}}srgbClr")
                    if rpr is not None
                    else None
                )
                run_val = clr_el.attrib.get("val", "").upper() if clr_el is not None else ""
                if not run_val:
                    txt = (run_el.findtext(f"{{{NS_A}}}t") or "")[:20]
                    errors.append(
                        f"{sf} run #{r_idx} ('{txt}'): missing explicit <a:rPr><a:solidFill><a:srgbClr/> "
                        "(OpenOffice will render black-on-black!)"
                    )
                else:
                    stats["run_colors"].add(run_val)
                    if bg_val and run_val == bg_val:
                        txt = (run_el.findtext(f"{{{NS_A}}}t") or "")[:20]
                        errors.append(
                            f"{sf} run #{r_idx} ('{txt}'): invisible text — run color #{run_val} equals slide bg #{bg_val}!"
                        )

    stats["bg_colors"] = sorted(stats["bg_colors"])
    stats["run_colors"] = sorted(stats["run_colors"])
    return len(errors) == 0, errors, stats


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Build and verify OpenOffice-safe 16:9 worship lyrics PPTX decks."
    )
    parser.add_argument("spec_json", nargs="?", help="Path to worship JSON spec file.")
    parser.add_argument("output_pptx", nargs="?", help="Destination .pptx path.")
    parser.add_argument("--theme", choices=sorted(THEMES.keys()), help="Override theme (black or white).")
    parser.add_argument("--position", choices=["top", "center"], help="Override text vertical placement.")
    parser.add_argument("--font", help="Override font family (default: Noto Sans KR).")
    parser.add_argument(
        "--backend",
        choices=["auto", "pptx", "ooxml"],
        default="auto",
        help="PPTX serializer backend (default: auto).",
    )
    parser.add_argument("--verify", metavar="PPTX_PATH", help="Verify an existing .pptx file and exit.")

    args = parser.parse_args(argv)

    if args.verify:
        ok, errors, stats = verify_pptx(Path(args.verify))
        if ok:
            print(
                f"VERIFY OK: {args.verify} | slides={stats['slides']} | runs={stats['runs']} "
                f"| bg={stats['bg_colors']} | fg={stats['run_colors']}"
            )
            return 0
        print(f"VERIFY FAILED: {args.verify}", file=sys.stderr)
        for err in errors:
            print(f"  - {err}", file=sys.stderr)
        return 1

    if not args.spec_json or not args.output_pptx:
        parser.error("Provide both spec_json and output_pptx, or use --verify PPTX_PATH.")

    spec_path = Path(args.spec_json)
    out_path = Path(args.output_pptx)
    try:
        spec = json.loads(spec_path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        print(f"ERROR: Spec file not found: {spec_path}", file=sys.stderr)
        return 2
    except json.JSONDecodeError as exc:
        print(f"ERROR: Invalid JSON in {spec_path}: {exc}", file=sys.stderr)
        return 2

    if args.font:
        spec["font"] = args.font

    try:
        deck_title, font_name, plans = build_slide_plans(
            spec,
            theme_override=args.theme,
            position_override=args.position,
        )
    except ValueError as exc:
        print(f"ERROR: Invalid spec: {exc}", file=sys.stderr)
        return 2

    backend_used = args.backend
    if backend_used == "auto":
        try:
            import pptx  # noqa: F401
            backend_used = "pptx"
        except ImportError:
            backend_used = "ooxml"

    if backend_used == "pptx":
        _write_python_pptx(out_path, deck_title, font_name, plans)
    else:
        _write_ooxml_pptx(out_path, deck_title, font_name, plans)

    ok, errors, stats = verify_pptx(out_path)
    if not ok:
        print(f"VERIFY FAILED after writing {out_path}:", file=sys.stderr)
        for err in errors:
            print(f"  - {err}", file=sys.stderr)
        return 1

    print(
        f"BUILT & VERIFY OK ({backend_used}): {out_path} | slides={stats['slides']} "
        f"| runs={stats['runs']} | bg={stats['bg_colors']} | fg={stats['run_colors']}"
    )
    for i, plan in enumerate(plans, start=1):
        print(f"  {i:02d}. {plan.label}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
