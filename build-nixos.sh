#!/usr/bin/env bash
# Build, test, install and uninstall Potluck Player with Nix (NixOS, or any Linux/macOS that has Nix).
#
#   ./build-nixos.sh                 build + test only. Installs NOTHING, registers NOTHING (prints what to run next)
#   ./build-nixos.sh install         build + test, then install into your profile and make it the default media player
#   ./build-nixos.sh uninstall       remove it from your profile and undo the default-player registration
#   ./build-nixos.sh status          show what is installed and which app opens video/mp4
#   ./build-nixos.sh run [files...]  build and start it without installing
#   ./build-nixos.sh check           only the unit tests, inside the dev shell
#
# Declarative alternative (NixOS configuration / home-manager): see "NixOS" in README.md.
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")"
say() { printf '\n\033[1;36m==>\033[0m %s\n' "$*"; }
die() { printf '\n\033[1;31mERROR:\033[0m %s\n' "$*" >&2; exit 1; }
MODE="${1:-build}"; shift || true
command -v nix >/dev/null || die "nix not found. Install it from https://nixos.org/download (NixOS has it already)."
NIX=(nix --extra-experimental-features "nix-command flakes")
REF="path:$PWD"          # 'path:' ignores git state, so files you have not committed are still built
PROFILE_BIN="$HOME/.nix-profile/bin"
[ -d "$PROFILE_BIN" ] || PROFILE_BIN="${XDG_STATE_HOME:-$HOME/.local/state}/nix/profile/bin"   # newer Nix keeps the profile here

# Names of profile entries that belong to this app, including the old name (like_potplayer). Prints one per line.
profile_entries() {
  "${NIX[@]}" profile list --json 2>/dev/null | python3 -c '
import json, sys
try: d = json.load(sys.stdin)
except ValueError: sys.exit(0)
els = d.get("elements", d)
items = els.items() if isinstance(els, dict) else enumerate(els)      # new Nix: name -> entry, old Nix: list (index)
for key, e in items:
    blob = json.dumps(e).lower()
    if any(w in blob for w in ("potluck", "like_potplayer", "like-potplayer")):
        print(key)'
}

unregister() {   # undo the default-player registration with whichever copy still exists
  for c in "$PROFILE_BIN/potluck" "$PROFILE_BIN/like_potplayer" "$PWD/result/bin/potluck"; do
    if [ -x "$c" ]; then "$c" --unregister-defaults 2>&1 | sed 's/^/    /' || true; return 0; fi
  done
  echo "    (no installed copy found to unregister from; run  potluck --unregister-defaults  yourself if the entries remain)"
}

case "$MODE" in
  check)
    say "Unit tests (dev shell)"
    "${NIX[@]}" develop "$REF" --command python -m pytest tests/test_config.py tests/test_windows_registry.py -q
    exit 0;;
  status)
    say "Profile entries"; e="$(profile_entries || true)"; [ -n "$e" ] && echo "$e" || echo "  none: Potluck Player is not installed in your profile"
    say "Default player for video/mp4"; xdg-mime query default video/mp4 2>/dev/null || echo "  (xdg-mime not available)"
    command -v potluck >/dev/null && echo "command: $(command -v potluck)" || echo "command: potluck is not on PATH"
    exit 0;;
  uninstall)
    say "Removing the default-player registration"; unregister
    say "Removing it from your Nix profile"
    entries="$(profile_entries || true)"
    if [ -z "$entries" ]; then echo "  nothing to remove: no Potluck Player (or like_potplayer) entry in your profile"; else
      # remove the highest index first so old-style numeric indices stay valid
      for k in $(printf '%s\n' "$entries" | sort -r); do echo "  nix profile remove $k"; "${NIX[@]}" profile remove "$k" || echo "  (could not remove '$k': run 'nix profile list' and remove it by hand)"; done
    fi
    say "Done. Optional clean-up"
    echo "  rm -f result                             # the build symlink in this folder"
    echo "  nix-collect-garbage -d                   # free the disk space of the removed packages"
    echo "  rm -rf ~/.config/potluck_player          # your settings (hotkeys, skins, resume positions): only if you want them gone"
    exit 0;;
  build|install|run) ;;
  *) die "usage: $0 [build|install|uninstall|status|run|check]";;
esac

say "[1/3] Building (first time downloads Qt and mpv from the binary cache)"
"${NIX[@]}" build "$REF#default" --print-build-logs -o result
BIN="$PWD/result/bin/potluck"
[ -x "$BIN" ] || die "result/bin/potluck was not produced"

say "[2/3] Testing the built program"
FAIL=0
"$BIN" --version >/dev/null                       && echo "PASS  starts"                           || FAIL=1
"$BIN" --list-actions >/dev/null                  && echo "PASS  loads its JSON config"          || FAIL=1
"$BIN" --self-test                                && echo "PASS  Qt and libmpv load"             || FAIL=1
"${NIX[@]}" develop "$REF" --command python -m pytest tests/test_config.py tests/test_windows_registry.py -q \
                                                  && echo "PASS  unit tests"                      || FAIL=1
[ "$FAIL" = 0 ] || die "a check failed (see above)"

say "[3/3] Built: $BIN"
case "$MODE" in
  run)     exec "$BIN" "$@";;
  install)
    say "Installing into your profile"
    old="$(profile_entries || true)"
    if [ -n "$old" ]; then          # an earlier install (also the old like_potplayer name) would conflict: replace it
      echo "  replacing the existing entry: $(echo $old)"; unregister
      for k in $(printf '%s\n' "$old" | sort -r); do "${NIX[@]}" profile remove "$k" >/dev/null || true; done
    fi
    # newer Nix calls it `profile add` (`install` is a deprecated alias)
    { "${NIX[@]}" profile add "$REF#default" || "${NIX[@]}" profile install "$REF#default"; } 2>&1 | tail -5
    INSTALLED="$PROFILE_BIN/potluck"; [ -x "$INSTALLED" ] || INSTALLED="$BIN"
    say "Registering as the default media player"
    if [ -L "$HOME/.config/mimeapps.list" ] && readlink -f "$HOME/.config/mimeapps.list" | grep -q /nix/store; then
      echo "Your mimeapps.list is managed by home-manager (read-only): set the default declaratively instead:"
      echo "   programs.potluck = { enable = true; defaultForMedia = true; };   # see README, NixOS"
    else
      "$INSTALLED" --register-defaults
    fi
    say "Installed: $INSTALLED"
    echo "  start it:        potluck movie.mkv           (or double-click a video in your file manager)"
    echo "  check:           ./build-nixos.sh status     and   xdg-mime query default video/mp4"
    echo "  remove again:    ./build-nixos.sh uninstall";;
  *) cat <<'TXT'

Nothing was installed or registered. What to do next:
  Try it now:   ./result/bin/potluck movie.mkv        or    nix run .#potluck -- movie.mkv
  Install:      ./build-nixos.sh install              (installs into your profile + registers as default player)
  Remove:       ./build-nixos.sh uninstall
  Declarative:  add the flake's module to your NixOS configuration or home-manager (README: NixOS)
TXT
esac
