#!/usr/bin/env python3
"""Helper utilities for Zoom School lecture transcripts and Korean study-guide linting.

Zero external dependencies (Python 3 stdlib only).

Subcommands:
    clean-vtt <input.vtt> [-o output.txt]
        Strip WebVTT headers/cue IDs and merge consecutive same-speaker fragments
        into compact timestamped paragraphs for accurate long-lecture synthesis.

    lint-summary <draft.md>
        Verify non-negotiable Korean study-guide style rules:
        1. Formal written voice (~이다/~했다/~한다): flags polite endings (~습니다/~해요)
           outside quoted strings.
        2. Zero "강사"/"화자"/"설교자" meta-labels in body prose.
        3. Compact Bible verse formatting (로마서4장7절): flags spaced or colon forms
           like "로마서 4장 7절" or "로마서 4:7".
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

VTT_TIMECODE_RE = re.compile(
    r"^(?P<start>(?:\d{2}:)?\d{2}:\d{2}\.\d{3})\s*-->\s*(?P<end>(?:\d{2}:)?\d{2}:\d{2}\.\d{3})"
)
SPEAKER_PREFIX_RE = re.compile(r"^(?P<speaker>[^:\n]{1,50}):\s+(?P<text>.+)$")
VTT_TAG_RE = re.compile(r"<[^>]+>")

# Korean Protestant 66-book names (for detecting improperly spaced citations)
KOREAN_BIBLE_BOOKS = (
    "창세기|출애굽기|레위기|민수기|신명기|여호수아|사사기|룻기|"
    "사무엘상|사무엘하|열왕기상|열왕기하|역대상|역대하|에스라|느헤미야|에스더|"
    "욥기|시편|잠언|전도서|아가|이사야|예레미야애가|예레미야|에스겔|다니엘|"
    "호세아|요엘|아모스|오바댜|요나|미가|나훔|하박국|스바냐|학개|스가랴|말라기|"
    "마태복음|마가복음|누가복음|요한복음|사도행전|로마서|"
    "고린도전서|고린도후서|갈라디아서|에베소서|빌립보서|골로새서|"
    "데살로니가전서|데살로니가후서|디모데전서|디모데후서|디도서|빌레몬서|"
    "히브리서|야고보서|베드로전서|베드로후서|요한일서|요한이서|요한삼서|유다서|요한계시록"
)

# Flags polite endings at sentence/clause boundaries outside quoted text
POLITE_ENDING_RE = re.compile(
    r"(?:습니다|입니다|합니다|됩니다|십니다|겠습니다|했습니다|였습니다|해요|예요|이에요|세요|하죠|군요)(?=[\s.,!?\)\]]|$)"
)
# Flags forbidden meta-labels in body narration
META_LABEL_RE = re.compile(r"(?:강사[는가의도]|강사님|화자[는가의]|설교자[는가의]|발표자[는가의])")
# Flags spaced or colon-formatted Korean Bible verse citations
# (e.g. "로마서 4장 7절", "로마서 4장7절", "로마서4장 7절", "로마서 4:7", "로마서4:7")
# while allowing natural Korean document titles like "# 요한계시록 6~7장 강의 정리".
BAD_BIBLE_SPACED_RE = re.compile(
    rf"(?P<book>{KOREAN_BIBLE_BOOKS})"
    r"(?:\s+\d+[장편]\s*\d+(?:[-~]\d+)?절|\d+[장편]\s+\d+(?:[-~]\d+)?절|\s*\d+:\d+(?:[-~]\d+)?)"
)
QUOTED_TEXT_RE = re.compile(r'["“][^"”]*["”]')


def clean_vtt_text(raw: str) -> str:
    """Convert raw WebVTT into clean merged speaker paragraphs with [HH:MM:SS] anchors."""
    normalized = raw.replace("\r\n", "\n").replace("\r", "\n")
    lines = normalized.split("\n")

    entries: list[tuple[str, str, str]] = []  # (hhmmss, speaker, text)
    i = 0
    n = len(lines)
    while i < n:
        line = lines[i].strip()
        m = VTT_TIMECODE_RE.match(line)
        if not m:
            i += 1
            continue
        start_ts = m.group("start").split(".")[0]
        if len(start_ts) == 5:  # MM:SS -> 00:MM:SS
            start_ts = f"00:{start_ts}"
        i += 1
        cue_text_parts: list[str] = []
        while i < n and lines[i].strip() != "":
            cleaned = VTT_TAG_RE.sub("", lines[i]).strip()
            if cleaned:
                cue_text_parts.append(cleaned)
            i += 1
        full_text = " ".join(cue_text_parts).strip()
        if not full_text:
            continue

        speaker = ""
        text = full_text
        sm = SPEAKER_PREFIX_RE.match(full_text)
        if sm:
            speaker = sm.group("speaker").strip()
            text = sm.group("text").strip()
        entries.append((start_ts, speaker, text))

    # Merge consecutive entries from the same speaker into readable blocks (max ~500 chars)
    merged_blocks: list[str] = []
    cur_ts = ""
    cur_speaker = ""
    cur_chunks: list[str] = []
    cur_len = 0

    def flush() -> None:
        nonlocal cur_chunks, cur_len
        if not cur_chunks:
            return
        body = " ".join(cur_chunks).strip()
        prefix = f"[{cur_ts}] {cur_speaker}: " if cur_speaker else f"[{cur_ts}] "
        merged_blocks.append(f"{prefix}{body}")
        cur_chunks = []
        cur_len = 0

    for ts, speaker, text in entries:
        # Skip exact immediate duplicate cue lines (common in auto-captions)
        if cur_chunks and cur_chunks[-1] == text:
            continue
        if cur_chunks and (speaker != cur_speaker or cur_len + len(text) > 500):
            flush()
        if not cur_chunks:
            cur_ts = ts
            cur_speaker = speaker
        cur_chunks.append(text)
        cur_len += len(text) + 1
    flush()

    return "\n\n".join(merged_blocks) + ("\n" if merged_blocks else "")


def lint_summary_text(text: str) -> list[str]:
    """Return list of human-readable style violations for a Korean lecture study guide."""
    issues: list[str] = []
    in_code_block = False

    for line_no, raw_line in enumerate(text.splitlines(), start=1):
        stripped = raw_line.strip()
        if stripped.startswith("```"):
            in_code_block = not in_code_block
            continue
        if in_code_block or not stripped:
            continue

        # Allow speaker name in top metadata bullet (e.g., "- **강의:** 찰리 샴프")
        if stripped.startswith("- **강의:**") or stripped.startswith("- **일시:**"):
            continue

        # Strip direct quotations before checking polite endings so verbatim verse quotes pass
        unquoted = QUOTED_TEXT_RE.sub('""', stripped)

        for m in POLITE_ENDING_RE.finditer(unquoted):
            issues.append(
                f"Line {line_no}: polite spoken ending '{m.group(0)}' found — rewrite in formal ~이다/~했다/~한다 style."
            )

        for m in META_LABEL_RE.finditer(unquoted):
            issues.append(
                f"Line {line_no}: forbidden meta-label '{m.group(0)}' — state the teaching directly without '강사/화자'."
            )

        for m in BAD_BIBLE_SPACED_RE.finditer(stripped):
            raw_ref = m.group(0)
            issues.append(
                f"Line {line_no}: non-compact Bible reference '{raw_ref}' — use zero-space Korean format (e.g., 로마서4장7절)."
            )

    return issues


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Clean Zoom .vtt transcripts and lint Korean lecture study guides."
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_vtt = sub.add_parser("clean-vtt", help="Clean WebVTT into compact timestamped paragraphs.")
    p_vtt.add_argument("input_vtt", help="Path to source .vtt file.")
    p_vtt.add_argument("-o", "--output", help="Optional output path (prints to stdout if omitted).")

    p_lint = sub.add_parser("lint-summary", help="Lint Korean lecture summary Markdown against house style.")
    p_lint.add_argument("summary_md", help="Path to Markdown draft file.")

    args = parser.parse_args(argv)

    if args.command == "clean-vtt":
        src = Path(args.input_vtt)
        if not src.exists():
            print(f"ERROR: VTT file not found: {src}", file=sys.stderr)
            return 2
        cleaned = clean_vtt_text(src.read_text(encoding="utf-8-sig"))
        if not cleaned.strip():
            print(f"ERROR: No valid VTT cues found in {src}", file=sys.stderr)
            return 1
        if args.output:
            out_p = Path(args.output)
            out_p.parent.mkdir(parents=True, exist_ok=True)
            out_p.write_text(cleaned, encoding="utf-8")
            para_count = len([p for p in cleaned.strip().split("\n\n") if p.strip()])
            print(f"CLEAN VTT OK: {out_p} ({para_count} paragraphs, {len(cleaned)} chars)")
        else:
            sys.stdout.write(cleaned)
        return 0

    if args.command == "lint-summary":
        md_path = Path(args.summary_md)
        if not md_path.exists():
            print(f"ERROR: Summary file not found: {md_path}", file=sys.stderr)
            return 2
        issues = lint_summary_text(md_path.read_text(encoding="utf-8"))
        if issues:
            print(f"LINT FAILED: {md_path} ({len(issues)} issue(s))", file=sys.stderr)
            for issue in issues:
                print(f"  - {issue}", file=sys.stderr)
            return 1
        print(f"LINT OK: {md_path} (formal ~이다/~했다 voice, zero '강사' labels, compact Bible refs)")
        return 0

    return 2


if __name__ == "__main__":
    raise SystemExit(main())
