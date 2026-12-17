#!/usr/bin/env bash
# LifeGuard installer for macOS and Linux.
# Usage: the one line command from the install guide (it downloads this file and runs it with bash).
set -euo pipefail

# Everything runs inside main, so a half downloaded script never runs.
main() {

# The release manifest: a page that names the current version and the Drive id of its zip.
MANIFEST="https://docs.google.com/document/d/1jGcYL1U15lzB7lGnzX1LDvAculKpBcrfDZihvcSzXfA/export?format=txt"
DEST="${LIFEGUARD_DIR:-$HOME/Documents/LifeGuard}"

say() { printf '\n%s\n' "$1"; }

# 1. Python 3.9 or newer
if ! command -v python3 >/dev/null 2>&1 || ! python3 -c 'import sys; sys.exit(0 if sys.version_info >= (3, 9) else 1)' >/dev/null 2>&1; then
  say "LifeGuard needs Python 3.9 or newer. Install it from https://www.python.org/downloads/ and run this command again."
  exit 1
fi

# 2. Never overwrite an existing LifeGuard
if [ -e "$DEST/.lifeguard" ]; then
  say "LifeGuard is already installed in $DEST. To update it: cd \"$DEST\" && python3 .lifeguard/lg.py update"
  exit 0
fi

# 3. Download the latest version (no git needed). LIFEGUARD_ZIP points to a local zip for testing.
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT
if [ -n "${LIFEGUARD_ZIP:-}" ]; then
  cp "$LIFEGUARD_ZIP" "$TMP/sb.zip"
else
  say "Downloading LifeGuard..."
  ZIPID="$(curl -fsSL "$MANIFEST" | python3 -c 'import re, sys; m = re.search(r"zip:\s*([A-Za-z0-9_-]{20,})", sys.stdin.read()); print(m.group(1) if m else "")')" || ZIPID=""
  if [ -z "$ZIPID" ]; then
    say "Could not read the release information. Check your internet connection and try again."
    exit 1
  fi
  curl -fsSL "https://drive.usercontent.google.com/download?id=$ZIPID&export=download&confirm=t" -o "$TMP/sb.zip"
fi
python3 -c 'import sys, zipfile; zipfile.ZipFile(sys.argv[1]).extractall(sys.argv[2])' "$TMP/sb.zip" "$TMP"
SRC=""
for d in "$TMP"/*/; do [ -d "$d/engine" ] && SRC="${d%/}"; done
if [ -z "$SRC" ]; then
  say "The download failed. Check your internet connection and try again."
  exit 1
fi

# 4. Build the folder
mkdir -p "$DEST/.lifeguard" "$DEST/.agents/skills" "$DEST/.claude/skills"
cp -R "$SRC/template/." "$DEST/"
cp -R "$SRC/engine/." "$DEST/.lifeguard/"
cp "$SRC/AGENTS.md" "$SRC/CLAUDE.md" "$SRC/GEMINI.md" "$DEST/"
cp -R "$SRC/.agents/skills/." "$DEST/.agents/skills/"
cp -R "$SRC/.agents/skills/." "$DEST/.claude/skills/"
for name in taxonomy.md config.json; do
  base="${name%.*}"; ext="${name##*.}"
  cp "$DEST/.lifeguard/$base.template.$ext" "$DEST/.lifeguard/$name"
done

# 5. Python packages (PDF text, page images, note checks). --user keeps them out of the system Python.
PKGS="pyyaml pypdf pypdfium2 pillow"
python3 -m pip install --user --quiet $PKGS >/dev/null 2>&1 \
  || python3 -m pip install --user --quiet --break-system-packages $PKGS >/dev/null 2>&1 \
  || say "Could not install the Python packages ($PKGS). LifeGuard's first chat will show how."

# 6. Health check
(cd "$DEST" && python3 .lifeguard/lg.py env) || true

say "LifeGuard is installed in: $DEST"
say "Next: open this folder in Obsidian (Open folder as vault, then Trust author and enable plugins). The dashboard opens with a link to the settings page."
if [ -z "${LIFEGUARD_NO_OPEN:-}" ]; then open "$DEST" 2>/dev/null || xdg-open "$DEST" 2>/dev/null || true; fi
}

main "$@"
