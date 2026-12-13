#!/usr/bin/env bash
# Per-user installer shipped inside the .tar.gz. No root needed.
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DEST="${PREFIX:-$HOME/.local}/opt/potluck_player"
BINDIR="${PREFIX:-$HOME/.local}/bin"
if [ "${1:-}" = "--uninstall" ]; then
  [ -x "$DEST/potluck" ] && "$DEST/potluck" --unregister-defaults || true
  rm -rf "$DEST" "$BINDIR/potluck"; echo "Removed."; exit 0
fi
mkdir -p "$DEST" "$BINDIR"
rm -rf "$DEST"; cp -r "$HERE/app" "$DEST"
ln -sf "$DEST/potluck" "$BINDIR/potluck"
"$DEST/potluck" --register-defaults
case ":$PATH:" in *":$BINDIR:"*) ;; *) echo "Note: add $BINDIR to your PATH to start it from a terminal.";; esac
