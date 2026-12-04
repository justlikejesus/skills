#!/usr/bin/env python3
"""
Hancom-safe A4 .docx print layout builder and overflow verifier for JLJM.

Supports 5 ministry print presets:
  - nametags_8up    : A4 Portrait 2x4 name tags (14 mm hole-punch top zone, logo, dashed cut lines)
  - form_2up        : A4 Portrait 1x2 cut-line application forms with optional logo-embedded QR
  - team_signs_4up  : A4 Landscape 2x2 large team/room/floor signs
  - roster_1page    : A4 Portrait/Landscape single-page auto-fitted roster table
  - lodging_table   : A4 Portrait lodging rooming & check-in signature table

Zero mandatory third-party dependencies for `build` and `verify` (uses Python stdlib OOXML).
Optional `make-qr` subcommand requires `qrcode` and `Pillow`.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import re
import struct
import sys
import xml.etree.ElementTree as ET
import zipfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from xml.sax.saxutils import escape

# ---------------------------------------------------------------------------
# Physical & OOXML constants (every value justified, no magic numbers)
# ---------------------------------------------------------------------------
# 1 inch = 25.4 mm = 1440 twips (dxa) = 914400 EMU
TWIPS_PER_MM = 1440.0 / 25.4      # 56.692913...
EMU_PER_MM = 914400.0 / 25.4      # 36000.0 exact

# ISO 216 A4 exact dimensions in mm
A4_SHORT_MM = 210.0
A4_LONG_MM = 297.0

# Hancom 한글 adds ~1.0-1.8 mm of hidden table border & trailing-paragraph slack
# compared to Word; reserving 2.0 mm guarantees zero accidental 2nd-page spillover.
HANCOM_SAFETY_SLACK_MM = 2.0

# Default East Asian + Latin font installed across Windows, macOS, and Hancom Office
DEFAULT_FONT = "Malgun Gothic"

# Brand accent colors (JLJ Ministries palette)
COLOR_PRIMARY = "1E293B"   # Deep slate navy for headers/names
COLOR_CRIMSON = "B91C1C"   # JLJ crimson accent
COLOR_GOLD = "B8985A"      # JLJ warm gold accent
COLOR_MUTED = "64748B"     # Secondary caption gray
COLOR_CUTLINE = "999999"   # Dashed cut-line gray
COLOR_BORDER = "CBD5E1"    # Subtle inner table border
COLOR_HEADER_BG = "F1F5F9" # Light neutral table header fill
COLOR_ZEBRA_BG = "F8FAFC"  # Subtle alternating row fill

# Digit + Korean floor/group unit pattern prone to awkward wraps in Hancom
HANCOM_UNIT_PATTERN = re.compile(r"(\d)(층|호|조|기|반|동)")

W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
R_NS = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
WP_NS = "http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing"
A_NS = "http://schemas.openxmlformats.org/drawingml/2006/main"
PIC_NS = "http://schemas.openxmlformats.org/drawingml/2006/picture"


def mm_to_twips(mm: float) -> int:
    return int(round(mm * TWIPS_PER_MM))


def twips_to_mm(twips: int) -> float:
    return twips / TWIPS_PER_MM


def mm_to_emu(mm: float) -> int:
    return int(round(mm * EMU_PER_MM))


def apply_hancom_zwj(text: str, enabled: bool = True) -> str:
    """Bind ASCII digits to Korean floor/group units (e.g. '1층' -> '1\\u200d층') for Hancom."""
    if not enabled or not text:
        return text
    return HANCOM_UNIT_PATTERN.sub("\\1\u200d\\2", text)


def xml_text(text: str, zwj: bool = True) -> str:
    return escape(apply_hancom_zwj(str(text), enabled=zwj))


def read_image_dimensions(path: Path) -> tuple[int, int, str]:
    """Return (width_px, height_px, ext) for PNG or JPEG without requiring Pillow."""
    data = path.read_bytes()
    # PNG signature: 89 50 4E 47 0D 0A 1A 0A, IHDR width/height at offset 16..24
    if data[:8] == b"\x89PNG\r\n\x1a\n" and len(data) >= 24:
        w, h = struct.unpack(">II", data[16:24])
        return w, h, "png"
    # Fallback to Pillow for JPEG/WebP/etc.
    try:
        from PIL import Image  # type: ignore

        with Image.open(path) as img:
            w, h = img.size
            fmt = (img.format or "PNG").lower()
            ext = "jpeg" if fmt in ("jpg", "jpeg") else "png"
            return w, h, ext
    except Exception as exc:
        raise ValueError(
            f"Unsupported image format or missing Pillow for '{path}': {exc}. "
            "Supply a PNG file or install Pillow (`pip install pillow`)."
        ) from exc


@dataclass
class PageConfig:
    orientation: str  # "portrait" | "landscape"
    margin_top_mm: float
    margin_bottom_mm: float
    margin_left_mm: float
    margin_right_mm: float

    @property
    def width_mm(self) -> float:
        return A4_LONG_MM if self.orientation == "landscape" else A4_SHORT_MM

    @property
    def height_mm(self) -> float:
        return A4_SHORT_MM if self.orientation == "landscape" else A4_LONG_MM

    @property
    def printable_width_mm(self) -> float:
        return self.width_mm - self.margin_left_mm - self.margin_right_mm

    @property
    def printable_height_mm(self) -> float:
        return self.height_mm - self.margin_top_mm - self.margin_bottom_mm

    @property
    def max_safe_height_mm(self) -> float:
        return self.printable_height_mm - HANCOM_SAFETY_SLACK_MM


class DocxBuilder:
    """Minimal, deterministic OOXML .docx builder tuned for Hancom 한글 compatibility."""

    def __init__(self, page: PageConfig, font: str = DEFAULT_FONT, zwj: bool = True) -> None:
        self.page = page
        self.font = font
        self.zwj = zwj
        self.body_blocks: list[str] = []
        self.media: list[tuple[str, str, bytes]] = []  # (rId, media_filename, bytes)
        self._next_docpr_id = 1
        self._image_cache: dict[str, tuple[str, int, int]] = {}  # path -> (rId, w_px, h_px)

    def register_image(self, image_path: str | Path) -> tuple[str, int, int]:
        path = Path(image_path).expanduser().resolve()
        if not path.is_file():
            raise FileNotFoundError(f"Image file not found: {path}")
        key = str(path)
        if key in self._image_cache:
            return self._image_cache[key]
        w_px, h_px, ext = read_image_dimensions(path)
        idx = len(self.media) + 1
        rid = f"rIdImg{idx}"
        filename = f"image{idx}.{ext}"
        self.media.append((rid, filename, path.read_bytes()))
        self._image_cache[key] = (rid, w_px, h_px)
        return rid, w_px, h_px

    def make_drawing_run(self, image_path: str | Path, max_w_mm: float, max_h_mm: float) -> str:
        rid, w_px, h_px = self.register_image(image_path)
        scale = min(max_w_mm / max(w_px, 1), max_h_mm / max(h_px, 1))
        cx = mm_to_emu(w_px * scale)
        cy = mm_to_emu(h_px * scale)
        docpr_id = self._next_docpr_id
        self._next_docpr_id += 1
        return (
            f'<w:r><w:drawing>'
            f'<wp:inline distT="0" distB="0" distL="0" distR="0">'
            f'<wp:extent cx="{cx}" cy="{cy}"/>'
            f'<wp:effectExtent l="0" t="0" r="0" b="0"/>'
            f'<wp:docPr id="{docpr_id}" name="Picture {docpr_id}"/>'
            f'<wp:cNvGraphicFramePr><a:graphicFrameLocks noChangeAspect="1"/></wp:cNvGraphicFramePr>'
            f'<a:graphic><a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/picture">'
            f'<pic:pic>'
            f'<pic:nvPicPr><pic:cNvPr id="{docpr_id}" name="img{docpr_id}"/><pic:cNvPicPr/></pic:nvPicPr>'
            f'<pic:blipFill><a:blip r:embed="{rid}"/><a:stretch><a:fillRect/></a:stretch></pic:blipFill>'
            f'<pic:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="{cx}" cy="{cy}"/></a:xfrm>'
            f'<a:prstGeom prst="rect"><a:avLst/></a:prstGeom></pic:spPr>'
            f'</pic:pic></a:graphicData></a:graphic></wp:inline></w:drawing></w:r>'
        )

    def make_run(
        self,
        text: str,
        size_pt: float = 10.0,
        bold: bool = False,
        color: str = COLOR_PRIMARY,
    ) -> str:
        sz = int(round(size_pt * 2))
        b_tag = "<w:b/><w:bCs/>" if bold else ""
        font_esc = escape(self.font)
        rpr = (
            f'<w:rPr>'
            f'<w:rFonts w:ascii="{font_esc}" w:hAnsi="{font_esc}" '
            f'w:eastAsia="{font_esc}" w:cs="{font_esc}"/>'
            f'{b_tag}'
            f'<w:color w:val="{color}"/>'
            f'<w:sz w:val="{sz}"/><w:szCs w:val="{sz}"/>'
            f'</w:rPr>'
        )
        parts = text.split("\n")
        inner = "<w:br/>".join(f'<w:t xml:space="preserve">{xml_text(p, self.zwj)}</w:t>' for p in parts)
        return f"<w:r>{rpr}{inner}</w:r>"

    def make_paragraph(
        self,
        runs_xml: str,
        align: str = "left",
        space_before_pt: float = 0.0,
        space_after_pt: float = 0.0,
        line_pt: float | None = None,
    ) -> str:
        before = int(round(space_before_pt * 20))
        after = int(round(space_after_pt * 20))
        if line_pt is not None:
            spacing = (
                f'<w:spacing w:before="{before}" w:after="{after}" '
                f'w:line="{int(round(line_pt * 20))}" w:lineRule="exact"/>'
            )
        else:
            spacing = f'<w:spacing w:before="{before}" w:after="{after}" w:line="240" w:lineRule="auto"/>'
        return f'<w:p><w:pPr><w:jc w:val="{align}"/>{spacing}</w:pPr>{runs_xml}</w:p>'

    def make_cell(
        self,
        content_xml: str,
        width_mm: float,
        valign: str = "center",
        fill: str | None = None,
        margins_mm: tuple[float, float, float, float] = (1.5, 2.0, 1.5, 2.0),
        borders: dict[str, tuple[str, int, str]] | None = None,
        grid_span: int = 1,
    ) -> str:
        top_m, right_m, bottom_m, left_m = margins_mm
        tc_pr = [f'<w:tcW w:w="{mm_to_twips(width_mm)}" w:type="dxa"/>']
        if grid_span > 1:
            tc_pr.append(f'<w:gridSpan w:val="{grid_span}"/>')
        if borders:
            b_parts = []
            for side in ("top", "left", "bottom", "right"):
                if side in borders:
                    style, sz, col = borders[side]
                    b_parts.append(f'<w:{side} w:val="{style}" w:sz="{sz}" w:space="0" w:color="{col}"/>')
            tc_pr.append(f'<w:tcBorders>{"".join(b_parts)}</w:tcBorders>')
        if fill:
            tc_pr.append(f'<w:shd w:val="clear" w:color="auto" w:fill="{fill}"/>')
        tc_pr.append(
            f'<w:tcMar>'
            f'<w:top w:w="{mm_to_twips(top_m)}" w:type="dxa"/>'
            f'<w:bottom w:w="{mm_to_twips(bottom_m)}" w:type="dxa"/>'
            f'<w:left w:w="{mm_to_twips(left_m)}" w:type="dxa"/>'
            f'<w:right w:w="{mm_to_twips(right_m)}" w:type="dxa"/>'
            f'</w:tcMar>'
        )
        tc_pr.append(f'<w:vAlign w:val="{valign}"/>')
        return f'<w:tc><w:tcPr>{"".join(tc_pr)}</w:tcPr>{content_xml}</w:tc>'

    def make_row(self, cells_xml: str, height_mm: float, is_header: bool = False) -> str:
        hdr = "<w:tblHeader/>" if is_header else ""
        return (
            f'<w:tr><w:trPr>'
            f'<w:trHeight w:val="{mm_to_twips(height_mm)}" w:hRule="exact"/>'
            f'<w:cantSplit/>{hdr}</w:trPr>{cells_xml}</w:tr>'
        )

    def make_table(
        self,
        col_widths_mm: list[float],
        rows_xml: list[str],
        border_style: str = "single",
        border_sz: int = 4,
        border_color: str = COLOR_BORDER,
        inside_h: tuple[str, int, str] | None = None,
        inside_v: tuple[str, int, str] | None = None,
    ) -> str:
        total_w = mm_to_twips(sum(col_widths_mm))
        ih_style, ih_sz, ih_col = inside_h or (border_style, border_sz, border_color)
        iv_style, iv_sz, iv_col = inside_v or (border_style, border_sz, border_color)
        borders_xml = (
            f'<w:tblBorders>'
            f'<w:top w:val="{border_style}" w:sz="{border_sz}" w:space="0" w:color="{border_color}"/>'
            f'<w:left w:val="{border_style}" w:sz="{border_sz}" w:space="0" w:color="{border_color}"/>'
            f'<w:bottom w:val="{border_style}" w:sz="{border_sz}" w:space="0" w:color="{border_color}"/>'
            f'<w:right w:val="{border_style}" w:sz="{border_sz}" w:space="0" w:color="{border_color}"/>'
            f'<w:insideH w:val="{ih_style}" w:sz="{ih_sz}" w:space="0" w:color="{ih_col}"/>'
            f'<w:insideV w:val="{iv_style}" w:sz="{iv_sz}" w:space="0" w:color="{iv_col}"/>'
            f'</w:tblBorders>'
        )
        grid_cols = "".join(f'<w:gridCol w:w="{mm_to_twips(w)}"/>' for w in col_widths_mm)
        return (
            f'<w:tbl><w:tblPr>'
            f'<w:tblW w:w="{total_w}" w:type="dxa"/>'
            f'<w:tblLayout w:type="fixed"/>'
            f'{borders_xml}'
            f'</w:tblPr>'
            f'<w:tblGrid>{grid_cols}</w:tblGrid>'
            f'{"".join(rows_xml)}</w:tbl>'
        )

    def add_page_break(self) -> None:
        self.body_blocks.append(
            '<w:p><w:pPr><w:spacing w:before="0" w:after="0" w:line="20" w:lineRule="exact"/></w:pPr>'
            '<w:r><w:rPr><w:sz w:val="2"/></w:rPr><w:br w:type="page"/></w:r></w:p>'
        )

    def add_block(self, xml_block: str) -> None:
        self.body_blocks.append(xml_block)

    def save(self, output_path: Path) -> None:
        orient_attr = ' w:orient="landscape"' if self.page.orientation == "landscape" else ""
        sect_pr = (
            f'<w:sectPr>'
            f'<w:pgSz w:w="{mm_to_twips(self.page.width_mm)}" '
            f'w:h="{mm_to_twips(self.page.height_mm)}"{orient_attr}/>'
            f'<w:pgMar w:top="{mm_to_twips(self.page.margin_top_mm)}" '
            f'w:right="{mm_to_twips(self.page.margin_right_mm)}" '
            f'w:bottom="{mm_to_twips(self.page.margin_bottom_mm)}" '
            f'w:left="{mm_to_twips(self.page.margin_left_mm)}" '
            f'w:header="0" w:footer="0" w:gutter="0"/>'
            f'</w:sectPr>'
        )
        # Mandatory 1pt trailing paragraph prevents Hancom/Word empty page 2 after full-page tables
        trailing_anchor = (
            '<w:p><w:pPr><w:spacing w:before="0" w:after="0" w:line="20" w:lineRule="exact"/></w:pPr>'
            '<w:r><w:rPr><w:sz w:val="2"/></w:rPr></w:r></w:p>'
        )
        document_xml = (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            f'<w:document xmlns:w="{W_NS}" xmlns:r="{R_NS}" '
            f'xmlns:wp="{WP_NS}" xmlns:a="{A_NS}" xmlns:pic="{PIC_NS}">'
            f'<w:body>{"".join(self.body_blocks)}{trailing_anchor}{sect_pr}</w:body>'
            f'</w:document>'
        )

        font_esc = escape(self.font)
        styles_xml = (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            f'<w:styles xmlns:w="{W_NS}">'
            '<w:docDefaults><w:rPrDefault><w:rPr>'
            f'<w:rFonts w:ascii="{font_esc}" w:hAnsi="{font_esc}" '
            f'w:eastAsia="{font_esc}" w:cs="{font_esc}"/>'
            '<w:sz w:val="20"/><w:szCs w:val="20"/>'
            '</w:rPr></w:rPrDefault>'
            '<w:pPrDefault><w:pPr>'
            '<w:spacing w:before="0" w:after="0" w:line="240" w:lineRule="auto"/>'
            '</w:pPr></w:pPrDefault></w:docDefaults>'
            '<w:style w:type="paragraph" w:default="1" w:styleId="Normal">'
            '<w:name w:val="Normal"/></w:style>'
            '</w:styles>'
        )

        rels_entries = [
            '<Relationship Id="rIdStyles" '
            'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" '
            'Target="styles.xml"/>'
        ]
        for rid, filename, _ in self.media:
            rels_entries.append(
                f'<Relationship Id="{rid}" '
                'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" '
                f'Target="media/{filename}"/>'
            )
        doc_rels_xml = (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            f'{"".join(rels_entries)}</Relationships>'
        )

        root_rels_xml = (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1" '
            'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" '
            'Target="word/document.xml"/>'
            '</Relationships>'
        )

        content_types_xml = (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
            '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
            '<Default Extension="xml" ContentType="application/xml"/>'
            '<Default Extension="png" ContentType="image/png"/>'
            '<Default Extension="jpeg" ContentType="image/jpeg"/>'
            '<Default Extension="jpg" ContentType="image/jpeg"/>'
            '<Override PartName="/word/document.xml" '
            'ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
            '<Override PartName="/word/styles.xml" '
            'ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/>'
            '</Types>'
        )

        output_path.parent.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(output_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
            zf.writestr("[Content_Types].xml", content_types_xml)
            zf.writestr("_rels/.rels", root_rels_xml)
            zf.writestr("word/document.xml", document_xml)
            zf.writestr("word/styles.xml", styles_xml)
            zf.writestr("word/_rels/document.xml.rels", doc_rels_xml)
            for _, filename, raw in self.media:
                zf.writestr(f"word/media/{filename}", raw)


# ---------------------------------------------------------------------------
# Preset Builders
# ---------------------------------------------------------------------------

def build_nametags_8up(spec: dict[str, Any], zwj: bool) -> DocxBuilder:
    # A4 Portrait: 210x297 mm; margins 8/8/10/10 -> printable 190x281 mm.
    # 2x4 grid: 95.0 mm x 69.0 mm -> total height 276.0 mm <= 279.0 mm safe budget.
    page = PageConfig("portrait", 8.0, 8.0, 10.0, 10.0)
    doc = DocxBuilder(page, font=spec.get("font", DEFAULT_FONT), zwj=zwj)
    items: list[dict[str, Any]] = spec.get("items", [])
    if not items:
        raise ValueError("nametags_8up requires a non-empty 'items' array.")

    event_subtitle = spec.get("event_subtitle", "Just Like Jesus Ministries")
    logo_path = spec.get("logo_path")
    card_w = page.printable_width_mm / 2.0  # 95.0 mm
    card_h = 69.0                           # 4 * 69 = 276 mm (<= 279 mm safe)
    # 14 mm top cell margin guarantees lanyard hole-punch clearance
    card_margins = (14.0, 5.0, 4.0, 5.0)

    total_pages = math.ceil(len(items) / 8)
    for page_idx in range(total_pages):
        if page_idx > 0:
            doc.add_page_break()
        chunk = items[page_idx * 8 : (page_idx + 1) * 8]
        while len(chunk) < 8:
            chunk.append({})

        rows_xml = []
        for r in range(4):
            cells_xml = []
            for c in range(2):
                item = chunk[r * 2 + c]
                if not item:
                    content = doc.make_paragraph("", align="center")
                else:
                    paras = []
                    if logo_path:
                        paras.append(
                            doc.make_paragraph(
                                doc.make_drawing_run(logo_path, max_w_mm=22.0, max_h_mm=9.0),
                                align="center",
                                space_after_pt=2.0,
                            )
                        )
                    sub = item.get("event_subtitle", event_subtitle)
                    if sub:
                        paras.append(
                            doc.make_paragraph(
                                doc.make_run(sub, size_pt=8.5, bold=False, color=COLOR_MUTED),
                                align="center",
                                space_after_pt=4.0,
                            )
                        )
                    name = item.get("name", "")
                    name_size = 24.0 if len(name) <= 4 else 19.0
                    paras.append(
                        doc.make_paragraph(
                            doc.make_run(name, size_pt=name_size, bold=True, color=COLOR_PRIMARY),
                            align="center",
                            space_after_pt=2.0,
                        )
                    )
                    if item.get("en_name"):
                        paras.append(
                            doc.make_paragraph(
                                doc.make_run(item["en_name"], size_pt=10.5, bold=False, color=COLOR_MUTED),
                                align="center",
                                space_after_pt=3.0,
                            )
                        )
                    meta_parts = [p for p in (item.get("role"), item.get("group")) if p]
                    if meta_parts:
                        paras.append(
                            doc.make_paragraph(
                                doc.make_run("  |  ".join(meta_parts), size_pt=11.0, bold=True, color=COLOR_CRIMSON),
                                align="center",
                                space_before_pt=2.0,
                            )
                        )
                    content = "".join(paras)
                cells_xml.append(
                    doc.make_cell(content, width_mm=card_w, valign="top", margins_mm=card_margins)
                )
            rows_xml.append(doc.make_row("".join(cells_xml), height_mm=card_h))

        doc.add_block(
            doc.make_table(
                [card_w, card_w],
                rows_xml,
                border_style="dashed",
                border_sz=6,
                border_color=COLOR_CUTLINE,
            )
        )
    return doc


def build_form_2up(spec: dict[str, Any], zwj: bool) -> DocxBuilder:
    # A4 Portrait: margins 8/8/12/12 -> printable 186x281 mm.
    # Top half (135 mm) + cut line (6 mm) + bottom half (135 mm) = 276 mm <= 279 mm.
    page = PageConfig("portrait", 8.0, 8.0, 12.0, 12.0)
    doc = DocxBuilder(page, font=spec.get("font", DEFAULT_FONT), zwj=zwj)

    title = spec.get("title", "신청서")
    subtitle = spec.get("subtitle", "Just Like Jesus Ministries")
    fields: list[dict[str, str]] = spec.get("fields", [])
    if not fields:
        raise ValueError("form_2up requires a non-empty 'fields' array.")
    notice = spec.get("notice", "")
    qr_path = spec.get("qr_path")
    qr_caption = spec.get("qr_caption", "QR 스캔 신청")

    usable_w = page.printable_width_mm  # 186 mm
    label_w = 46.0
    value_w = usable_w - label_w
    header_h = 28.0 if qr_path else 18.0
    notice_h = 11.0 if notice else 0.0
    avail_fields_h = 135.0 - header_h - notice_h
    field_row_h = min(16.0, math.floor((avail_fields_h / len(fields)) * 100.0) / 100.0)
    if field_row_h < 7.5:
        raise ValueError(
            f"form_2up has too many fields ({len(fields)}) for a 135 mm half-page "
            f"(row height {field_row_h:.1f} mm < 7.5 mm minimum). Reduce to <= 12 fields."
        )

    def build_half_rows() -> list[str]:
        rows: list[str] = []
        # Header band (title on left, optional QR on right)
        if qr_path:
            title_col_w = usable_w - 34.0
            qr_col_w = 34.0
            # Fit inside 2-column grid by using colspan=2 with nested compact layout?
            # Avoid nested tables for Hancom stability: use a 3-column table grid across the whole form!
            left_xml = (
                doc.make_paragraph(doc.make_run(title, size_pt=16.0, bold=True, color=COLOR_PRIMARY), space_after_pt=2.0)
                + doc.make_paragraph(doc.make_run(subtitle, size_pt=9.5, color=COLOR_MUTED))
            )
            right_xml = (
                doc.make_paragraph(
                    doc.make_drawing_run(qr_path, max_w_mm=22.0, max_h_mm=22.0),
                    align="center",
                )
                + doc.make_paragraph(
                    doc.make_run(qr_caption, size_pt=7.5, bold=True, color=COLOR_MUTED),
                    align="center",
                )
            )
            rows.append(
                doc.make_row(
                    doc.make_cell(left_xml, width_mm=title_col_w, fill=COLOR_HEADER_BG, grid_span=2, margins_mm=(2.0, 3.0, 2.0, 4.0))
                    + doc.make_cell(right_xml, width_mm=qr_col_w, fill=COLOR_HEADER_BG, margins_mm=(1.0, 1.0, 1.0, 1.0)),
                    height_mm=header_h,
                )
            )
        else:
            hdr_xml = (
                doc.make_paragraph(doc.make_run(title, size_pt=15.0, bold=True, color=COLOR_PRIMARY), align="center", space_after_pt=1.5)
                + doc.make_paragraph(doc.make_run(subtitle, size_pt=9.0, color=COLOR_MUTED), align="center")
            )
            rows.append(
                doc.make_row(
                    doc.make_cell(hdr_xml, width_mm=usable_w, fill=COLOR_HEADER_BG, grid_span=3 if qr_path else 2),
                    height_mm=header_h,
                )
            )

        for field in fields:
            lbl = field.get("label", "")
            hint = field.get("hint", "")
            lbl_cell = doc.make_cell(
                doc.make_paragraph(doc.make_run(lbl, size_pt=10.0, bold=True, color=COLOR_PRIMARY), align="center"),
                width_mm=label_w,
                fill=COLOR_ZEBRA_BG,
                margins_mm=(1.5, 2.0, 1.5, 2.0),
            )
            val_cell = doc.make_cell(
                doc.make_paragraph(doc.make_run(hint, size_pt=9.5, color=COLOR_MUTED)),
                width_mm=value_w,
                grid_span=2 if qr_path else 1,
                margins_mm=(1.5, 3.0, 1.5, 3.0),
            )
            rows.append(doc.make_row(lbl_cell + val_cell, height_mm=field_row_h))

        if notice:
            rows.append(
                doc.make_row(
                    doc.make_cell(
                        doc.make_paragraph(doc.make_run(notice, size_pt=8.5, color=COLOR_MUTED)),
                        width_mm=usable_w,
                        grid_span=3 if qr_path else 2,
                        margins_mm=(1.5, 3.0, 1.5, 3.0),
                    ),
                    height_mm=notice_h,
                )
            )
        return rows

    cols = [label_w, usable_w - label_w - 34.0, 34.0] if qr_path else [label_w, value_w]
    cut_borders = {
        "top": ("dashed", 6, COLOR_CUTLINE),
        "bottom": ("dashed", 6, COLOR_CUTLINE),
        "left": ("none", 0, "auto"),
        "right": ("none", 0, "auto"),
    }
    cut_row = doc.make_row(
        doc.make_cell(
            doc.make_paragraph(
                doc.make_run("- - - - - - - - - -  절 취 선  - - - - - - - - - -", size_pt=8.0, color=COLOR_CUTLINE),
                align="center",
            ),
            width_mm=usable_w,
            grid_span=len(cols),
            borders=cut_borders,
            margins_mm=(0.5, 1.0, 0.5, 1.0),
        ),
        height_mm=6.0,
    )

    all_rows = build_half_rows() + [cut_row] + build_half_rows()
    doc.add_block(doc.make_table(cols, all_rows, border_style="single", border_sz=6, border_color=COLOR_PRIMARY))
    return doc


def build_team_signs_4up(spec: dict[str, Any], zwj: bool) -> DocxBuilder:
    # A4 Landscape: 297x210 mm; margins 8/8/10/10 -> printable 277x194 mm.
    # 2x2 grid: 138.5 mm x 95.0 mm -> total height 190.0 mm <= 192.0 mm safe budget.
    page = PageConfig("landscape", 8.0, 8.0, 10.0, 10.0)
    doc = DocxBuilder(page, font=spec.get("font", DEFAULT_FONT), zwj=zwj)
    items: list[dict[str, Any]] = spec.get("items", [])
    if not items:
        raise ValueError("team_signs_4up requires a non-empty 'items' array.")

    card_w = page.printable_width_mm / 2.0  # 138.5 mm
    card_h = 95.0                           # 2 * 95 = 190 mm (<= 192 mm safe)
    total_pages = math.ceil(len(items) / 4)

    for page_idx in range(total_pages):
        if page_idx > 0:
            doc.add_page_break()
        chunk = items[page_idx * 4 : (page_idx + 1) * 4]
        while len(chunk) < 4:
            chunk.append({})

        rows_xml = []
        for r in range(2):
            cells_xml = []
            for c in range(2):
                item = chunk[r * 2 + c]
                if not item:
                    content = doc.make_paragraph("", align="center")
                else:
                    paras = [
                        doc.make_paragraph(
                            doc.make_run(item.get("headline", ""), size_pt=36.0, bold=True, color=COLOR_PRIMARY),
                            align="center",
                            space_after_pt=6.0,
                        )
                    ]
                    if item.get("subline"):
                        paras.append(
                            doc.make_paragraph(
                                doc.make_run(item["subline"], size_pt=16.0, bold=True, color=COLOR_CRIMSON),
                                align="center",
                                space_after_pt=8.0,
                            )
                        )
                    if item.get("footer"):
                        paras.append(
                            doc.make_paragraph(
                                doc.make_run(item["footer"], size_pt=10.0, color=COLOR_MUTED),
                                align="center",
                            )
                        )
                    content = "".join(paras)
                cells_xml.append(doc.make_cell(content, width_mm=card_w, valign="center", margins_mm=(6.0, 6.0, 6.0, 6.0)))
            rows_xml.append(doc.make_row("".join(cells_xml), height_mm=card_h))

        doc.add_block(
            doc.make_table([card_w, card_w], rows_xml, border_style="dashed", border_sz=6, border_color=COLOR_CUTLINE)
        )
    return doc


def build_table_sheet(spec: dict[str, Any], zwj: bool, is_lodging: bool) -> DocxBuilder:
    orientation = spec.get("orientation", "portrait")
    page = PageConfig(orientation, 10.0, 10.0, 10.0, 10.0)
    doc = DocxBuilder(page, font=spec.get("font", DEFAULT_FONT), zwj=zwj)

    title = spec.get("title", "숙소 배정 및 체크인표" if is_lodging else "참가자 명단")
    subtitle = spec.get("subtitle", "")
    rows_data: list[list[Any]] = spec.get("rows", [])
    if not rows_data:
        raise ValueError("Table preset requires a non-empty 'rows' array.")

    default_cols = (
        [
            {"header": "호실", "width_pct": 14, "align": "center"},
            {"header": "층/건물", "width_pct": 12, "align": "center"},
            {"header": "배정 인원", "width_pct": 42, "align": "left"},
            {"header": "인원", "width_pct": 10, "align": "center"},
            {"header": "열쇠/체크인 서명", "width_pct": 22, "align": "center"},
        ]
        if is_lodging
        else [
            {"header": "No", "width_pct": 8, "align": "center"},
            {"header": "이름", "width_pct": 18, "align": "center"},
            {"header": "소속/조", "width_pct": 18, "align": "center"},
            {"header": "연락처", "width_pct": 24, "align": "center"},
            {"header": "비고", "width_pct": 32, "align": "left"},
        ]
    )
    columns = spec.get("columns") or default_cols
    pct_sum = sum(col["width_pct"] for col in columns)
    col_widths = [page.printable_width_mm * (col["width_pct"] / pct_sum) for col in columns]

    title_h = 13.0 if subtitle else 10.0
    header_h = 8.5
    allow_multipage = bool(spec.get("allow_multipage", False))
    min_row_h = 8.5 if is_lodging else 5.2
    preferred_row_h = float(spec.get("row_height_mm", 10.5 if is_lodging else 8.0))

    avail_h = page.max_safe_height_mm - title_h - header_h
    if not allow_multipage:
        needed_h = len(rows_data) * preferred_row_h
        if needed_h <= avail_h:
            row_h = preferred_row_h
        else:
            fitted_h = math.floor((avail_h / len(rows_data)) * 100.0) / 100.0
            if fitted_h < min_row_h:
                max_rows = int(avail_h // min_row_h)
                raise ValueError(
                    f"Single-page overflow: {len(rows_data)} rows require at least "
                    f"{len(rows_data) * min_row_h + title_h + header_h:.1f} mm, exceeding safe "
                    f"A4 printable height ({page.max_safe_height_mm:.1f} mm). "
                    f"Max rows on 1 page: {max_rows}. Split across pages (allow_multipage: true) "
                    "or switch to a 2-column layout."
                )
            row_h = fitted_h
        chunks = [rows_data]
    else:
        row_h = preferred_row_h
        rows_per_page = max(1, int(avail_h // row_h))
        chunks = [rows_data[i : i + rows_per_page] for i in range(0, len(rows_data), rows_per_page)]

    body_font_pt = 8.5 if row_h < 6.5 else 9.5

    for p_idx, chunk in enumerate(chunks):
        if p_idx > 0:
            doc.add_page_break()
        table_rows: list[str] = []

        # Title row merged across all columns keeps height 100% deterministic in Hancom
        title_runs = doc.make_paragraph(
            doc.make_run(title, size_pt=13.5, bold=True, color=COLOR_PRIMARY),
            align="center",
            space_after_pt=1.0 if subtitle else 0.0,
        )
        if subtitle:
            page_tag = f" ({p_idx + 1}/{len(chunks)})" if len(chunks) > 1 else ""
            title_runs += doc.make_paragraph(
                doc.make_run(f"{subtitle}{page_tag}", size_pt=8.5, color=COLOR_MUTED),
                align="center",
            )
        title_borders = {
            "top": ("none", 0, "auto"),
            "left": ("none", 0, "auto"),
            "right": ("none", 0, "auto"),
            "bottom": ("single", 12, COLOR_PRIMARY),
        }
        table_rows.append(
            doc.make_row(
                doc.make_cell(
                    title_runs,
                    width_mm=page.printable_width_mm,
                    grid_span=len(columns),
                    borders=title_borders,
                    margins_mm=(1.0, 2.0, 1.5, 2.0),
                ),
                height_mm=title_h,
            )
        )

        # Column headers
        hdr_cells = []
        for col, w in zip(columns, col_widths):
            hdr_cells.append(
                doc.make_cell(
                    doc.make_paragraph(doc.make_run(col["header"], size_pt=9.5, bold=True, color=COLOR_PRIMARY), align="center"),
                    width_mm=w,
                    fill=COLOR_HEADER_BG,
                    margins_mm=(1.0, 1.5, 1.0, 1.5),
                )
            )
        table_rows.append(doc.make_row("".join(hdr_cells), height_mm=header_h, is_header=True))

        # Data rows
        for r_idx, row in enumerate(chunk):
            fill = COLOR_ZEBRA_BG if r_idx % 2 == 1 else None
            cells = []
            for c_idx, (col, w) in enumerate(zip(columns, col_widths)):
                val = str(row[c_idx]) if c_idx < len(row) and row[c_idx] is not None else ""
                align = col.get("align", "left")
                cells.append(
                    doc.make_cell(
                        doc.make_paragraph(doc.make_run(val, size_pt=body_font_pt, color=COLOR_PRIMARY), align=align),
                        width_mm=w,
                        fill=fill,
                        margins_mm=(0.8, 1.8, 0.8, 1.8),
                    )
                )
            table_rows.append(doc.make_row("".join(cells), height_mm=row_h))

        doc.add_block(doc.make_table(col_widths, table_rows, border_style="single", border_sz=4, border_color=COLOR_BORDER))

    return doc


# ---------------------------------------------------------------------------
# Verification Engine
# ---------------------------------------------------------------------------

def verify_docx(docx_path: Path) -> list[str]:
    """
    Validate OOXML well-formedness, A4 geometry, Hancom fixed-layout rules,
    embedded media integrity, and strict per-page height overflow budget.
    Returns list of error strings (empty list == PASS).
    """
    errors: list[str] = []
    if not docx_path.is_file():
        return [f"File not found: {docx_path}"]

    try:
        with zipfile.ZipFile(docx_path, "r") as zf:
            names = set(zf.namelist())
            for req in ("[Content_Types].xml", "_rels/.rels", "word/document.xml", "word/_rels/document.xml.rels"):
                if req not in names:
                    errors.append(f"Missing required OOXML part: {req}")
            if errors:
                return errors

            # Parse every XML part
            parsed: dict[str, ET.Element] = {}
            for name in names:
                if name.endswith(".xml") or name.endswith(".rels"):
                    try:
                        parsed[name] = ET.fromstring(zf.read(name))
                    except ET.ParseError as exc:
                        errors.append(f"Malformed XML in {name}: {exc}")
            if errors:
                return errors

            doc_root = parsed["word/document.xml"]
            rels_root = parsed["word/_rels/document.xml.rels"]
            body = doc_root.find(f"{{{W_NS}}}body")
            if body is None:
                return ["Missing w:body element in word/document.xml"]

            # 1. Verify A4 page dimensions & margins
            sect_pr = body.find(f"{{{W_NS}}}sectPr")
            if sect_pr is None:
                errors.append("Missing w:sectPr page layout definition")
                return errors
            pg_sz = sect_pr.find(f"{{{W_NS}}}pgSz")
            pg_mar = sect_pr.find(f"{{{W_NS}}}pgMar")
            if pg_sz is None or pg_mar is None:
                errors.append("Missing w:pgSz or w:pgMar in w:sectPr")
                return errors

            w_mm = twips_to_mm(int(pg_sz.attrib[f"{{{W_NS}}}w"]))
            h_mm = twips_to_mm(int(pg_sz.attrib[f"{{{W_NS}}}h"]))
            is_a4_portrait = abs(w_mm - A4_SHORT_MM) < 1.0 and abs(h_mm - A4_LONG_MM) < 1.0
            is_a4_landscape = abs(w_mm - A4_LONG_MM) < 1.0 and abs(h_mm - A4_SHORT_MM) < 1.0
            if not (is_a4_portrait or is_a4_landscape):
                errors.append(f"Non-A4 page size detected: {w_mm:.1f} x {h_mm:.1f} mm")

            top_mm = twips_to_mm(int(pg_mar.attrib[f"{{{W_NS}}}top"]))
            bot_mm = twips_to_mm(int(pg_mar.attrib[f"{{{W_NS}}}bottom"]))
            left_mm = twips_to_mm(int(pg_mar.attrib[f"{{{W_NS}}}left"]))
            right_mm = twips_to_mm(int(pg_mar.attrib[f"{{{W_NS}}}right"]))
            printable_w_mm = w_mm - left_mm - right_mm
            safe_h_mm = h_mm - top_mm - bot_mm - HANCOM_SAFETY_SLACK_MM

            # 2. Verify media relationships
            rel_targets = {
                rel.attrib["Id"]: rel.attrib["Target"]
                for rel in rels_root
                if "Id" in rel.attrib and "Target" in rel.attrib
            }
            for blip in doc_root.iter(f"{{{A_NS}}}blip"):
                rid = blip.attrib.get(f"{{{R_NS}}}embed")
                if not rid or rid not in rel_targets:
                    errors.append(f"Image blip references missing relationship: {rid}")
                else:
                    media_part = f"word/{rel_targets[rid]}"
                    if media_part not in names:
                        errors.append(f"Relationship {rid} target missing from zip: {media_part}")

            # 3. Verify tables, fixed layout, exact row heights, and per-page height overflow
            page_num = 1
            page_height_mm = 0.0
            for child in list(body):
                tag = child.tag
                if tag == f"{{{W_NS}}}tbl":
                    tbl_pr = child.find(f"{{{W_NS}}}tblPr")
                    layout = tbl_pr.find(f"{{{W_NS}}}tblLayout") if tbl_pr is not None else None
                    if layout is None or layout.attrib.get(f"{{{W_NS}}}type") != "fixed":
                        errors.append(f"Page {page_num}: table missing fixed layout (w:tblLayout w:type='fixed')")

                    tbl_grid = child.find(f"{{{W_NS}}}tblGrid")
                    if tbl_grid is not None:
                        grid_w_mm = sum(twips_to_mm(int(gc.attrib[f"{{{W_NS}}}w"])) for gc in tbl_grid)
                        if grid_w_mm > printable_w_mm + 0.5:
                            errors.append(
                                f"Page {page_num}: table width {grid_w_mm:.1f} mm exceeds printable width {printable_w_mm:.1f} mm"
                            )

                    for r_i, tr in enumerate(child.findall(f"{{{W_NS}}}tr"), start=1):
                        tr_pr = tr.find(f"{{{W_NS}}}trPr")
                        tr_h = tr_pr.find(f"{{{W_NS}}}trHeight") if tr_pr is not None else None
                        if tr_h is None or tr_h.attrib.get(f"{{{W_NS}}}hRule") != "exact":
                            errors.append(f"Page {page_num} row {r_i}: missing exact row height (w:hRule='exact')")
                        else:
                            page_height_mm += twips_to_mm(int(tr_h.attrib[f"{{{W_NS}}}val"]))
                elif tag == f"{{{W_NS}}}p":
                    has_page_break = any(
                        br.attrib.get(f"{{{W_NS}}}type") == "page"
                        for br in child.iter(f"{{{W_NS}}}br")
                    )
                    if has_page_break:
                        if page_height_mm > safe_h_mm + 0.2:
                            errors.append(
                                f"Page {page_num}: height {page_height_mm:.1f} mm exceeds Hancom safe budget {safe_h_mm:.1f} mm"
                            )
                        page_num += 1
                        page_height_mm = 0.0

            if page_height_mm > safe_h_mm + 0.2:
                errors.append(
                    f"Page {page_num}: height {page_height_mm:.1f} mm exceeds Hancom safe budget {safe_h_mm:.1f} mm"
                )
    except zipfile.BadZipFile as exc:
        errors.append(f"Invalid .docx zip archive: {exc}")

    return errors


# ---------------------------------------------------------------------------
# Optional Logo-Embedded QR Generator
# ---------------------------------------------------------------------------

def make_qr_code(url: str, output_path: Path, logo_path: Path | None, box_size: int = 12) -> None:
    try:
        import qrcode  # type: ignore
        from PIL import Image  # type: ignore
    except ImportError as exc:
        raise RuntimeError(
            "Generating QR codes requires `qrcode` and `Pillow`. "
            "Install them with: pip install qrcode pillow"
        ) from exc

    qr = qrcode.QRCode(
        version=None,
        error_correction=qrcode.constants.ERROR_CORRECT_H,  # 30% damage recovery for center logo
        box_size=box_size,
        border=2,
    )
    qr.add_data(url)
    qr.make(fit=True)
    img = qr.make_image(fill_color="black", back_color="white").convert("RGBA")

    if logo_path:
        if not logo_path.is_file():
            raise FileNotFoundError(f"Logo file not found: {logo_path}")
        logo = Image.open(logo_path).convert("RGBA")
        # Cap center logo to 18% of QR width with white quiet pad so cameras scan reliably
        max_logo = int(img.width * 0.18)
        logo.thumbnail((max_logo, max_logo), Image.Resampling.LANCZOS)
        pad = max(6, int(max_logo * 0.12))
        plate_w = logo.width + pad * 2
        plate_h = logo.height + pad * 2
        plate = Image.new("RGBA", (plate_w, plate_h), (255, 255, 255, 255))
        plate.paste(logo, (pad, pad), logo)
        pos = ((img.width - plate_w) // 2, (img.height - plate_h) // 2)
        img.paste(plate, pos, plate)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    img.convert("RGB").save(output_path, format="PNG")


# ---------------------------------------------------------------------------
# CLI Entrypoint
# ---------------------------------------------------------------------------

def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Build and verify Hancom-safe A4 ministry print layouts (.docx)."
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_build = sub.add_parser("build", help="Build a .docx from a JSON layout spec and verify it.")
    p_build.add_argument("--spec", required=True, type=Path, help="Path to JSON layout spec.")
    p_build.add_argument("--output", required=True, type=Path, help="Output .docx file path.")
    p_build.add_argument(
        "--no-zwj",
        action="store_true",
        help="Disable ZWJ (U+200D) insertion on Korean floor/unit tokens like '1층'.",
    )

    p_verify = sub.add_parser("verify", help="Verify an existing .docx for A4 & Hancom overflow safety.")
    p_verify.add_argument("--docx", required=True, type=Path, help="Path to .docx to verify.")

    p_qr = sub.add_parser("make-qr", help="Generate a scannable Error-Correction-H QR PNG with optional centered logo.")
    p_qr.add_argument("--url", required=True, help="Destination URL (use t.jljm.org short URL when possible).")
    p_qr.add_argument("--output", required=True, type=Path, help="Output PNG path.")
    p_qr.add_argument("--logo", type=Path, default=None, help="Optional PNG logo to embed in the center.")

    args = parser.parse_args(argv)

    try:
        if args.command == "build":
            if not args.spec.is_file():
                print(f"ERROR: Spec file not found: {args.spec}", file=sys.stderr)
                return 1
            spec = json.loads(args.spec.read_text(encoding="utf-8"))
            preset = spec.get("preset")
            zwj = not args.no_zwj

            if preset == "nametags_8up":
                doc = build_nametags_8up(spec, zwj=zwj)
            elif preset == "form_2up":
                doc = build_form_2up(spec, zwj=zwj)
            elif preset == "team_signs_4up":
                doc = build_team_signs_4up(spec, zwj=zwj)
            elif preset == "roster_1page":
                doc = build_table_sheet(spec, zwj=zwj, is_lodging=False)
            elif preset == "lodging_table":
                doc = build_table_sheet(spec, zwj=zwj, is_lodging=True)
            else:
                print(
                    f"ERROR: Unknown preset '{preset}'. "
                    "Valid presets: nametags_8up, form_2up, team_signs_4up, roster_1page, lodging_table",
                    file=sys.stderr,
                )
                return 1

            doc.save(args.output)
            errors = verify_docx(args.output)
            if errors:
                print("OVERFLOW / VERIFICATION CHECK: FAIL", file=sys.stderr)
                for err in errors:
                    print(f"  - {err}", file=sys.stderr)
                return 1
            print(f"BUILT: {args.output}")
            print(f"PRESET: {preset} | ZWJ: {'ON' if zwj else 'OFF'} | OVERFLOW CHECK: PASS")
            return 0

        if args.command == "verify":
            errors = verify_docx(args.docx)
            if errors:
                print("VERIFY: FAIL", file=sys.stderr)
                for err in errors:
                    print(f"  - {err}", file=sys.stderr)
                return 1
            print(f"VERIFY: PASS ({args.docx})")
            return 0

        if args.command == "make-qr":
            make_qr_code(args.url, args.output, args.logo)
            print(f"QR CREATED: {args.output}")
            return 0

    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
