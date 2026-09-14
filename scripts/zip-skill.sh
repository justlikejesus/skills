#!/usr/bin/env bash
# Package one skill folder as a zip for uploading to claude.ai (Settings → Capabilities → Skills)
# or ChatGPT. The archive contains the skill folder itself (SKILL.md inside it).
#
#   scripts/zip-skill.sh <plugin> <skill> [out-dir]
#   scripts/zip-skill.sh ministries-images image-prompting ~/Downloads
set -euo pipefail

plugin="${1:?usage: zip-skill.sh <plugin> <skill> [out-dir]}"
skill="${2:?usage: zip-skill.sh <plugin> <skill> [out-dir]}"
out_dir="${3:-$(pwd)/dist}"

root="$(cd "$(dirname "$0")/.." && pwd)"
src="$root/plugins/$plugin/skills/$skill"
[ -f "$src/SKILL.md" ] || { echo "no SKILL.md at $src" >&2; exit 1; }

mkdir -p "$out_dir"
out="$out_dir/$skill.zip"
rm -f "$out"
( cd "$src/.." && zip -qr "$out" "$skill" -x '*.DS_Store' '__MACOSX/*' )
echo "$out ($(du -h "$out" | cut -f1))"
