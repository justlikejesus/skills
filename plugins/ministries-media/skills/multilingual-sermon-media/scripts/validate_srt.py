#!/usr/bin/env python3
"""Validate .srt subtitle structure and timecode preservation across translations.

Zero external dependencies (Python 3 stdlib only).

Usage:
    python3 scripts/validate_srt.py translated.srt [--lang en]
    python3 scripts/validate_srt.py --source original.srt translated.srt [--lang en] [--max-chars 42]
"""

from __future__ import annotations

import argparse
import re
import sys
from dataclasses import dataclass
from pathlib import Path

TIMECODE_RE = re.compile(
    r"^(?P<h1>\d{2}):(?P<m1>\d{2}):(?P<s1>\d{2}),(?P<ms1>\d{3})"
    r"\s*-->\s*"
    r"(?P<h2>\d{2}):(?P<m2>\d{2}):(?P<s2>\d{2}),(?P<ms2>\d{3})$"
)

LANG_MAX_CHARS: dict[str, int] = {
    "en": 42,
    "es": 42,
    "fr": 42,
    "pt": 42,
    "vi": 42,
    "ru": 38,
    "ar": 38,
    "ko": 20,
    "ja": 20,
    "zh": 20,
}


@dataclass
class SrtCue:
    index_raw: str
    index: int | None
    timecode_line: str
    start_ms: int | None
    end_ms: int | None
    lines: list[str]
    block_num: int


def parse_time_ms(h: str, m: str, s: str, ms: str) -> int:
    hi, mi, si, msi = int(h), int(m), int(s), int(ms)
    if mi >= 60 or si >= 60:
        raise ValueError(f"Minutes/seconds out of range: {h}:{m}:{s},{ms}")
    return (((hi * 60) + mi) * 60 + si) * 1000 + msi


def parse_srt(path: Path) -> tuple[list[SrtCue], list[str]]:
    raw = path.read_text(encoding="utf-8-sig")
    normalized = raw.replace("\r\n", "\n").replace("\r", "\n").strip()
    if not normalized:
        return [], [f"{path}: file is empty."]

    blocks = re.split(r"\n{2,}", normalized)
    cues: list[SrtCue] = []
    errors: list[str] = []

    for b_idx, block in enumerate(blocks, start=1):
        raw_lines = block.split("\n")
        if len(raw_lines) < 2:
            errors.append(f"{path} block #{b_idx}: incomplete cue block (needs index, timecode, text).")
            continue

        idx_str = raw_lines[0].strip()
        tc_str = raw_lines[1].strip()
        text_lines = [ln.rstrip() for ln in raw_lines[2:] if ln.strip() != ""]

        cue_idx: int | None = None
        if idx_str.isdigit():
            cue_idx = int(idx_str)
        else:
            errors.append(f"{path} block #{b_idx}: invalid cue index '{idx_str}'.")

        start_ms: int | None = None
        end_ms: int | None = None
        m = TIMECODE_RE.match(tc_str)
        if not m:
            errors.append(f"{path} block #{b_idx}: invalid timecode '{tc_str}'.")
        else:
            try:
                start_ms = parse_time_ms(m["h1"], m["m1"], m["s1"], m["ms1"])
                end_ms = parse_time_ms(m["h2"], m["m2"], m["s2"], m["ms2"])
                if end_ms <= start_ms:
                    errors.append(
                        f"{path} cue #{cue_idx or b_idx}: end time must be greater than start time ({tc_str})."
                    )
            except ValueError as exc:
                errors.append(f"{path} cue #{cue_idx or b_idx}: {exc}")

        if not text_lines:
            errors.append(f"{path} cue #{cue_idx or b_idx}: empty subtitle text.")

        cues.append(
            SrtCue(
                index_raw=idx_str,
                index=cue_idx,
                timecode_line=tc_str,
                start_ms=start_ms,
                end_ms=end_ms,
                lines=text_lines,
                block_num=b_idx,
            )
        )

    # Check sequential numbering and non-decreasing start timestamps
    prev_start: int | None = None
    for pos, cue in enumerate(cues, start=1):
        if cue.index is not None and cue.index != pos:
            errors.append(
                f"{path} block #{cue.block_num}: cue index is {cue.index}, expected {pos}."
            )
        if cue.start_ms is not None and prev_start is not None and cue.start_ms < prev_start:
            errors.append(
                f"{path} cue #{cue.index or pos}: start timestamp moves backward ({cue.timecode_line})."
            )
        if cue.start_ms is not None:
            prev_start = cue.start_ms

    return cues, errors


def check_readability(cues: list[SrtCue], max_chars: int, max_lines: int) -> list[str]:
    warnings: list[str] = []
    for cue in cues:
        cid = cue.index or cue.block_num
        if len(cue.lines) > max_lines:
            warnings.append(f"cue #{cid}: has {len(cue.lines)} lines (recommended <= {max_lines}).")
        for l_idx, line in enumerate(cue.lines, start=1):
            # Strip basic HTML italics tags (<i>...</i>) when measuring visible text width
            visible = re.sub(r"<[^>]+>", "", line).strip()
            if len(visible) > max_chars:
                warnings.append(
                    f"cue #{cid} line {l_idx}: {len(visible)} chars exceeds {max_chars} ('{visible[:32]}...')."
                )
    return warnings


def compare_source_and_target(source_cues: list[SrtCue], target_cues: list[SrtCue]) -> list[str]:
    errors: list[str] = []
    if len(source_cues) != len(target_cues):
        errors.append(
            f"Cue count mismatch: source has {len(source_cues)} cues, target has {len(target_cues)} cues."
        )
    for pos, (src, tgt) in enumerate(zip(source_cues, target_cues), start=1):
        if src.timecode_line != tgt.timecode_line:
            errors.append(
                f"Cue #{pos} timestamp drift: source '{src.timecode_line}' != target '{tgt.timecode_line}'."
            )
    return errors


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Validate .srt subtitle syntax, readability, and 1:1 timestamp preservation."
    )
    parser.add_argument("target_srt", help="Path to translated/target .srt file.")
    parser.add_argument("--source", help="Optional original source .srt to verify 1:1 cue & timestamp parity.")
    parser.add_argument(
        "--lang",
        choices=sorted(LANG_MAX_CHARS.keys()),
        default="en",
        help="Target language for line-length warnings (default: en).",
    )
    parser.add_argument("--max-chars", type=int, help="Override max visible characters per line.")
    parser.add_argument("--max-lines", type=int, default=2, help="Max lines per cue warning threshold (default: 2).")
    parser.add_argument(
        "--strict-warnings",
        action="store_true",
        help="Exit non-zero if readability warnings are found.",
    )

    args = parser.parse_args(argv)
    target_path = Path(args.target_srt)
    if not target_path.exists():
        print(f"ERROR: Target file not found: {target_path}", file=sys.stderr)
        return 2

    target_cues, errors = parse_srt(target_path)

    if args.source:
        source_path = Path(args.source)
        if not source_path.exists():
            print(f"ERROR: Source file not found: {source_path}", file=sys.stderr)
            return 2
        source_cues, src_errors = parse_srt(source_path)
        errors.extend(src_errors)
        errors.extend(compare_source_and_target(source_cues, target_cues))

    max_chars = args.max_chars if args.max_chars is not None else LANG_MAX_CHARS[args.lang]
    warnings = check_readability(target_cues, max_chars=max_chars, max_lines=args.max_lines)

    if errors:
        print(f"SRT VALIDATION FAILED: {target_path} ({len(errors)} error(s))", file=sys.stderr)
        for err in errors:
            print(f"  ERROR: {err}", file=sys.stderr)
        for warn in warnings[:10]:
            print(f"  WARN:  {warn}", file=sys.stderr)
        return 1

    print(
        f"SRT VALIDATION OK: {target_path} | cues={len(target_cues)} "
        f"| source_parity={'yes' if args.source else 'n/a'} | warnings={len(warnings)}"
    )
    for warn in warnings:
        print(f"  WARN: {warn}")

    if args.strict_warnings and warnings:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
