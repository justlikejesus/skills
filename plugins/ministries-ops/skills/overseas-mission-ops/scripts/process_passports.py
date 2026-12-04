#!/usr/bin/env python3
"""
Batch passport image processor for JLJM overseas mission operations.

Pipeline per passport image:
  1. Safe extraction if input is a .zip archive (guards against zip-slip paths)
  2. EXIF auto-orientation (fixes sideways phone captures)
  3. Landscape orientation normalization (passport bio spreads are horizontal)
  4. Conservative border trim (removes uniform desk margins while protecting MRZ/photo)
  5. Clean resize/fit to exact 1600x1126 JPEG (ICAO bio-page spread aspect ratio)
  6. NFC-normalized Korean/English filename sanitization (NNN_한글이름_ENGLISH_NAME.jpg)
  7. UTF-8-BOM manifest CSV output (`passport_manifest.csv`) + optional --verify gate

Requires Pillow (`pip install pillow`).
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import shutil
import sys
import tempfile
import unicodedata
import zipfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any

# ---------------------------------------------------------------------------
# Justified physical & image processing constants
# ---------------------------------------------------------------------------
# Travel agency / airline standard horizontal bio-page spread resolution (ratio ~1.421)
TARGET_WIDTH = 1600
TARGET_HEIGHT = 1126
TARGET_ASPECT = TARGET_WIDTH / TARGET_HEIGHT

# JPEG quality 92 preserves crisp MRZ OCR characters and passport portrait detail
# while keeping files lightweight (~250-500 KB each) for email/agency upload.
JPEG_QUALITY = 92

# Passport scans shorter than 800 px wide often have unreadable MRZ digits; warn staff.
MIN_RECOMMENDED_WIDTH = 800

# Portrait detection ratio: rotate only when clearly taller than wide (h > w * 1.05).
PORTRAIT_RATIO_THRESHOLD = 1.05

# Never auto-trim more than 35% of total width or height so the MRZ or portrait is never clipped.
MAX_TRIM_FRACTION = 0.35

# Smart fit threshold: if source aspect ratio is within 8% of target, gently center-crop
# to fill 1600x1126 cleanly; otherwise contain-pad with clean white margins to avoid clipping MRZ.
SMART_COVER_TOLERANCE = 0.08

SUPPORTED_EXTS = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".tif", ".tiff"}
ILLEGAL_FILENAME_CHARS = re.compile(r'[<>:"/\\|?*\x00-\x1f]+')
MULTI_UNDERSCORE = re.compile(r"_+")


def require_pillow() -> tuple[Any, Any, Any]:
    try:
        from PIL import Image, ImageChops, ImageOps  # type: ignore

        return Image, ImageChops, ImageOps
    except ImportError as exc:
        raise RuntimeError(
            "Pillow is required for passport image processing. "
            "Install it with: pip install pillow"
        ) from exc


def sanitize_token(value: str, uppercase_ascii: bool = False) -> str:
    """Normalize Hangul to NFC (prevents macOS NFD splits) and strip unsafe path characters."""
    text = unicodedata.normalize("NFC", value.strip())
    text = ILLEGAL_FILENAME_CHARS.sub("", text)
    text = re.sub(r"[\s\-]+", "_", text)
    text = MULTI_UNDERSCORE.sub("_", text).strip("_.")
    if uppercase_ascii:
        text = "".join(ch.upper() if "a" <= ch <= "z" else ch for ch in text)
    return text


def build_output_stem(
    seq: int,
    source_path: Path,
    mapping: dict[str, dict[str, str]],
) -> str:
    """Build standardized NNN_한글이름_ENGLISH_NAME stem using optional mapping or cleaned source stem."""
    raw_name = unicodedata.normalize("NFC", source_path.name)
    raw_stem = unicodedata.normalize("NFC", source_path.stem)
    parent_name = unicodedata.normalize("NFC", source_path.parent.name)

    entry = mapping.get(raw_name) or mapping.get(raw_stem) or mapping.get(parent_name)
    parts: list[str] = [f"{seq:03d}"]

    if entry:
        ko = sanitize_token(entry.get("ko_name", ""))
        en = sanitize_token(entry.get("en_name", ""), uppercase_ascii=True)
        if ko:
            parts.append(ko)
        if en:
            parts.append(en)
        if len(parts) == 1:
            parts.append(sanitize_token(raw_stem) or "PASSPORT")
    else:
        cleaned = sanitize_token(raw_stem)
        # Preserve Korean + uppercase English tokens when already present in filename
        cleaned = "".join(ch.upper() if "a" <= ch <= "z" else ch for ch in cleaned)
        parts.append(cleaned or "PASSPORT")

    return "_".join(parts)


def load_mapping(mapping_path: Path | None) -> dict[str, dict[str, str]]:
    """Load optional CSV or JSON mapping from source filename/folder -> {ko_name, en_name}."""
    if not mapping_path:
        return {}
    if not mapping_path.is_file():
        raise FileNotFoundError(f"Mapping file not found: {mapping_path}")

    result: dict[str, dict[str, str]] = {}
    if mapping_path.suffix.lower() == ".json":
        rows = json.loads(mapping_path.read_text(encoding="utf-8"))
        for row in rows:
            key = unicodedata.normalize("NFC", str(row.get("source_file", "")).strip())
            if key:
                result[key] = {
                    "ko_name": str(row.get("ko_name", "")).strip(),
                    "en_name": str(row.get("en_name", "")).strip(),
                }
        return result

    with mapping_path.open("r", encoding="utf-8-sig", newline="") as fh:
        reader = csv.DictReader(fh)
        for row in reader:
            key = unicodedata.normalize(
                "NFC",
                (row.get("source_file") or row.get("filename") or row.get("파일명") or "").strip(),
            )
            if key:
                result[key] = {
                    "ko_name": (row.get("ko_name") or row.get("이름") or row.get("한글이름") or "").strip(),
                    "en_name": (row.get("en_name") or row.get("영문이름") or row.get("english_name") or "").strip(),
                }
    return result


def safe_extract_zip(zip_path: Path, dest_dir: Path) -> None:
    """Extract zip safely while blocking directory traversal (zip-slip) and macOS junk."""
    dest_resolved = dest_dir.resolve()
    with zipfile.ZipFile(zip_path, "r") as zf:
        for member in zf.infolist():
            if member.is_dir():
                continue
            name = member.filename
            if name.startswith("__MACOSX/") or "/__MACOSX/" in name or Path(name).name.startswith("._"):
                continue
            target = (dest_resolved / name).resolve()
            if not str(target).startswith(str(dest_resolved) + "/") and target != dest_resolved:
                raise ValueError(f"Unsafe zip member path detected: {name}")
            target.parent.mkdir(parents=True, exist_ok=True)
            with zf.open(member, "r") as src, target.open("wb") as dst:
                shutil.copyfileobj(src, dst)


def collect_input_images(input_path: Path, temp_dir: Path | None) -> list[Path]:
    """Return sorted list of supported passport image files from a file, directory, or zip."""
    if not input_path.exists():
        raise FileNotFoundError(f"Input path not found: {input_path}")

    search_root = input_path
    if input_path.is_file():
        if input_path.suffix.lower() == ".zip":
            if temp_dir is None:
                raise RuntimeError("Internal error: temp_dir required for zip extraction.")
            safe_extract_zip(input_path, temp_dir)
            search_root = temp_dir
        elif input_path.suffix.lower() in SUPPORTED_EXTS:
            return [input_path]
        else:
            raise ValueError(f"Unsupported input file type: {input_path.suffix}")

    files = [
        p
        for p in sorted(search_root.rglob("*"), key=lambda x: unicodedata.normalize("NFC", str(x)))
        if p.is_file()
        and p.suffix.lower() in SUPPORTED_EXTS
        and not p.name.startswith("._")
        and "__MACOSX" not in p.parts
    ]
    return files


def conservative_border_trim(img: Any, Image: Any, ImageChops: Any) -> tuple[Any, bool]:
    """
    Trim uniform desk/scanner outer border based on corner background color.
    Guards against over-cropping by refusing trims that remove > MAX_TRIM_FRACTION.
    """
    w, h = img.size
    if w < 100 or h < 100:
        return img, False

    rgb = img.convert("RGB")
    # Sample 4 corner pixels to estimate uniform outer backdrop
    corners = [rgb.getpixel((2, 2)), rgb.getpixel((w - 3, 2)), rgb.getpixel((2, h - 3)), rgb.getpixel((w - 3, h - 3))]
    avg_bg = tuple(int(sum(c[i] for c in corners) / 4) for i in range(3))

    # Only trim if all 4 corners roughly agree (indicates uniform background around document)
    max_corner_spread = max(
        abs(c[i] - avg_bg[i]) for c in corners for i in range(3)
    )
    if max_corner_spread > 40:
        return img, False

    bg_img = Image.new("RGB", (w, h), avg_bg)
    diff = ImageChops.difference(rgb, bg_img).convert("L")
    # Threshold minor sensor noise (<= 24) out of border detection
    mask = diff.point(lambda px: 255 if px > 24 else 0)
    bbox = mask.getbbox()
    if not bbox:
        return img, False

    left, top, right, bottom = bbox
    # Add small 1.5% safety pad around detected content so edge lines/MRZ stay intact
    pad_x = max(4, int(w * 0.015))
    pad_y = max(4, int(h * 0.015))
    left = max(0, left - pad_x)
    top = max(0, top - pad_y)
    right = min(w, right + pad_x)
    bottom = min(h, bottom + pad_y)

    new_w = right - left
    new_h = bottom - top
    # Guard: skip if change is negligible (<2%) or overly aggressive (>35% removed)
    if new_w >= w * 0.98 and new_h >= h * 0.98:
        return img, False
    if new_w < w * (1.0 - MAX_TRIM_FRACTION) or new_h < h * (1.0 - MAX_TRIM_FRACTION):
        return img, False

    return img.crop((left, top, right, bottom)), True


def fit_to_target(img: Any, fit_mode: str, Image: Any, ImageOps: Any) -> Any:
    """Resize/fit image to exact TARGET_WIDTH x TARGET_HEIGHT without distorting aspect ratio."""
    w, h = img.size
    aspect = w / max(h, 1)
    rel_diff = abs(aspect - TARGET_ASPECT) / TARGET_ASPECT

    use_cover = fit_mode == "cover" or (fit_mode == "smart" and rel_diff <= SMART_COVER_TOLERANCE)
    if use_cover:
        return ImageOps.fit(
            img,
            (TARGET_WIDTH, TARGET_HEIGHT),
            method=Image.Resampling.LANCZOS,
            centering=(0.5, 0.5),
        )

    # Safe contain mode: preserve 100% of document pixels on clean white canvas
    contained = ImageOps.contain(img, (TARGET_WIDTH, TARGET_HEIGHT), method=Image.Resampling.LANCZOS)
    canvas = Image.new("RGB", (TARGET_WIDTH, TARGET_HEIGHT), (255, 255, 255))
    offset = ((TARGET_WIDTH - contained.width) // 2, (TARGET_HEIGHT - contained.height) // 2)
    canvas.paste(contained, offset)
    return canvas


@dataclass
class ManifestRow:
    seq: int
    source_file: str
    output_file: str
    orig_width: int
    orig_height: int
    exif_oriented: bool
    rotated_landscape: bool
    trimmed: bool
    final_width: int
    final_height: int
    file_size_kb: float
    status: str
    warnings: str


def verify_outputs(output_dir: Path, manifest_path: Path) -> list[str]:
    """Verify 1:1 manifest parity and exact 1600x1126 JPEG integrity for every OK entry."""
    Image, _, _ = require_pillow()
    errors: list[str] = []
    if not manifest_path.is_file():
        return [f"Manifest CSV not found: {manifest_path}"]

    seen_outputs: set[str] = set()
    with manifest_path.open("r", encoding="utf-8-sig", newline="") as fh:
        rows = list(csv.DictReader(fh))

    for row in rows:
        status = row.get("status", "")
        out_name = row.get("output_file", "")
        if status != "OK":
            continue
        if out_name in seen_outputs:
            errors.append(f"Duplicate output filename in manifest: {out_name}")
        seen_outputs.add(out_name)

        out_path = output_dir / out_name
        if not out_path.is_file():
            errors.append(f"Manifest output file missing on disk: {out_name}")
            continue
        try:
            with Image.open(out_path) as im:
                if im.size != (TARGET_WIDTH, TARGET_HEIGHT):
                    errors.append(
                        f"{out_name}: expected {TARGET_WIDTH}x{TARGET_HEIGHT}, got {im.size[0]}x{im.size[1]}"
                    )
                if im.format != "JPEG":
                    errors.append(f"{out_name}: expected JPEG, got {im.format}")
        except Exception as exc:
            errors.append(f"{out_name}: unreadable image ({exc})")

    actual_jpgs = {p.name for p in output_dir.glob("*.jpg")}
    orphans = actual_jpgs - seen_outputs
    if orphans:
        errors.append(f"Orphan JPEG(s) not listed in manifest: {sorted(orphans)}")

    return errors


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Batch EXIF-orient, rotate, crop/resize passport scans to 1600x1126 JPEG with manifest CSV."
    )
    parser.add_argument("--input", required=True, type=Path, help="Input directory, single image, or .zip archive.")
    parser.add_argument("--output", required=True, type=Path, help="Output directory for 1600x1126 JPEGs and manifest CSV.")
    parser.add_argument("--mapping", type=Path, default=None, help="Optional CSV/JSON mapping source_file -> ko_name, en_name.")
    parser.add_argument(
        "--rotate-portrait",
        choices=["ccw", "cw", "none"],
        default="ccw",
        help="Auto-rotate portrait scans to landscape (default: ccw = 90 deg counter-clockwise).",
    )
    parser.add_argument(
        "--fit-mode",
        choices=["smart", "contain", "cover"],
        default="smart",
        help="Resize strategy: 'smart' (default: cover within 8%% aspect, else white-padded contain), 'contain', or 'cover'.",
    )
    parser.add_argument("--no-trim", action="store_true", help="Disable conservative border trimming.")
    parser.add_argument("--dry-run", action="store_true", help="Plan filenames without writing output files.")
    parser.add_argument("--verify", action="store_true", help="Verify all written outputs against manifest after processing.")

    args = parser.parse_args(argv)

    try:
        Image, ImageChops, ImageOps = require_pillow()
        mapping = load_mapping(args.mapping)

        with tempfile.TemporaryDirectory(prefix="jljm_passports_") as tmp:
            files = collect_input_images(args.input, Path(tmp))
            if not files:
                print(f"ERROR: No supported image files found in {args.input}", file=sys.stderr)
                return 1

            if not args.dry_run:
                args.output.mkdir(parents=True, exist_ok=True)

            used_names: set[str] = set()
            manifest_rows: list[ManifestRow] = []
            failed_count = 0

            for seq, src in enumerate(files, start=1):
                base_stem = build_output_stem(seq, src, mapping)
                candidate = f"{base_stem}.jpg"
                dup_idx = 2
                while candidate.lower() in used_names:
                    candidate = f"{base_stem}_{dup_idx}.jpg"
                    dup_idx += 1
                used_names.add(candidate.lower())

                warnings: list[str] = []
                try:
                    with Image.open(src) as raw_img:
                        exif = raw_img.getexif()
                        orig_orient = exif.get(274, 1) if exif else 1
                        exif_oriented = orig_orient != 1

                        img = ImageOps.exif_transpose(raw_img).convert("RGB")
                        orig_w, orig_h = img.size

                        rotated_landscape = False
                        if args.rotate_portrait != "none" and orig_h > orig_w * PORTRAIT_RATIO_THRESHOLD:
                            angle = 90 if args.rotate_portrait == "ccw" else -90
                            img = img.rotate(angle, expand=True)
                            rotated_landscape = True

                        trimmed = False
                        if not args.no_trim:
                            img, trimmed = conservative_border_trim(img, Image, ImageChops)

                        if img.width < MIN_RECOMMENDED_WIDTH:
                            warnings.append(f"LOW_RES({img.width}x{img.height})")

                        final_img = fit_to_target(img, args.fit_mode, Image, ImageOps)
                        size_kb = 0.0
                        if not args.dry_run:
                            out_path = args.output / candidate
                            final_img.save(out_path, format="JPEG", quality=JPEG_QUALITY, optimize=True)
                            size_kb = round(out_path.stat().st_size / 1024.0, 1)

                        manifest_rows.append(
                            ManifestRow(
                                seq=seq,
                                source_file=unicodedata.normalize("NFC", src.name),
                                output_file=candidate,
                                orig_width=orig_w,
                                orig_height=orig_h,
                                exif_oriented=exif_oriented,
                                rotated_landscape=rotated_landscape,
                                trimmed=trimmed,
                                final_width=final_img.width,
                                final_height=final_img.height,
                                file_size_kb=size_kb,
                                status="DRY_RUN" if args.dry_run else "OK",
                                warnings="; ".join(warnings),
                            )
                        )
                except Exception as exc:
                    failed_count += 1
                    manifest_rows.append(
                        ManifestRow(
                            seq=seq,
                            source_file=unicodedata.normalize("NFC", src.name),
                            output_file="",
                            orig_width=0,
                            orig_height=0,
                            exif_oriented=False,
                            rotated_landscape=False,
                            trimmed=False,
                            final_width=0,
                            final_height=0,
                            file_size_kb=0.0,
                            status="FAILED",
                            warnings=str(exc),
                        )
                    )

            manifest_path = args.output / "passport_manifest.csv"
            if not args.dry_run:
                with manifest_path.open("w", encoding="utf-8-sig", newline="") as fh:
                    writer = csv.writer(fh)
                    writer.writerow(
                        [
                            "seq",
                            "source_file",
                            "output_file",
                            "orig_width",
                            "orig_height",
                            "exif_oriented",
                            "rotated_landscape",
                            "trimmed",
                            "final_width",
                            "final_height",
                            "file_size_kb",
                            "status",
                            "warnings",
                        ]
                    )
                    for r in manifest_rows:
                        writer.writerow(
                            [
                                r.seq,
                                r.source_file,
                                r.output_file,
                                r.orig_width,
                                r.orig_height,
                                r.exif_oriented,
                                r.rotated_landscape,
                                r.trimmed,
                                r.final_width,
                                r.final_height,
                                r.file_size_kb,
                                r.status,
                                r.warnings,
                            ]
                        )

            ok_count = sum(1 for r in manifest_rows if r.status in ("OK", "DRY_RUN"))
            warn_count = sum(1 for r in manifest_rows if r.warnings and r.status == "OK")
            print(f"PROCESSED: {ok_count}/{len(manifest_rows)} OK | FAILED: {failed_count} | WARNINGS: {warn_count}")
            if not args.dry_run:
                print(f"MANIFEST: {manifest_path}")

            if args.verify and not args.dry_run:
                errors = verify_outputs(args.output, manifest_path)
                if errors:
                    print("VERIFY: FAIL", file=sys.stderr)
                    for err in errors:
                        print(f"  - {err}", file=sys.stderr)
                    return 1
                print("VERIFY: PASS (100% 1600x1126 JPEG & manifest 1:1 parity)")

            return 1 if failed_count > 0 else 0

    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
