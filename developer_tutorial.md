# Developer tutorial

How potluck_player is put together, how to change it, and how to build and release it on Linux, NixOS and Windows.
Companion files: [README.md](README.md) (users), [AGENTS.md](AGENTS.md) (repo map), [SKILLS.md](SKILLS.md) (recipes for common changes), [PRD.md](PRD.md) (requirements and status), [BRANDING.md](BRANDING.md) (name, story, license), [THIRD_PARTY.md](THIRD_PARTY.md).

Every section is a commented script: read the comments, run the commands in order.

## 1. Set up a development environment

```bash
# --- Linux (Debian/Ubuntu) -----------------------------------------------------------------
sudo apt install python3 python3-venv libmpv2 ffmpeg xvfb          # Ubuntu 22.04 / Mint 21 / Debian 11: libmpv1
git clone <your fork> potluck_player && cd potluck_player
python3 -m venv .venv && . .venv/bin/activate
pip install -e . pytest pillow                                     # editable install: edits in potluck_player/ apply at once
python -m potluck_player ~/Videos/movie.mkv                        # run it
python -m potluck_player --list-actions                            # smoke test without a window

# --- NixOS / Nix ---------------------------------------------------------------------------
nix develop path:.            # or: nix-shell    (PySide6, python-mpv, libmpv, yt-dlp, ffmpeg, pytest, pillow)
potluck movie.mkv             # in the dev shell this runs the code in the current folder (= python -m potluck_player)

# --- Windows (PowerShell) ------------------------------------------------------------------
winget install Python.Python.3.12
python -m venv .venv ; .\.venv\Scripts\Activate.ps1
pip install -e . pytest pillow
# libmpv-2.dll must be found: put it next to the program, or
$env:POTLUCK_PLAYER_LIBMPV = "C:\libs\libmpv-2.dll"
python -m potluck_player C:\Videos\movie.mkv

# --- macOS ---------------------------------------------------------------------------------
brew install mpv && python3 -m venv .venv && . .venv/bin/activate && pip install -e . pytest pillow
```

Run the fast tests after every change (no display needed):

```bash
QT_QPA_PLATFORM=offscreen pytest tests/test_config.py tests/test_windows_registry.py -q
# They check: config merge/validation, every default hotkey names a real action and no key is bound twice,
# the Windows registry model, and that packaging/linux/potluck_player.desktop matches associations.json.
# If the .desktop test fails after you edited defaults/associations.json:  python tools/gen_desktop.py
```

## 2. How the code is organised

```text
potluck_player/cli.py        argparse, --self-test, single instance (QLocalServer/QLocalSocket), starts Player
potluck_player/config.py     layered JSON: defaults < user folder < --config; validation with file/line messages
potluck_player/actions.py    THE list of functions (id, argument types, description) - hotkeys, mouse, skin buttons,
                             menus and macros all call these
potluck_player/app.py        Player (main window) with one method a_<action> per action, context menu, preferences,
                             fullscreen overlay, shortcut wiring
potluck_player/video.py      MpvGLWidget (OpenGL) and MpvSoftWidget (software); picks one at start
potluck_player/dsfskin.py    .dsf loader (zip + XML) and the widgets that draw the skin: AdvBar, TitleBar, Border
potluck_player/associations.py   default-app registration per OS (desktop file + mimeapps.list, Windows registry)
potluck_player/defaults/     hotkeys.json mouse.json branding.json associations.json (the shipped defaults)
packaging/ build-*.sh build-windows.ps1 flake.nix shell.nix tools/   see sections 5-7
```

**From key press to mpv:** `Player` reads `cfg.hotkeys`, creates one `QShortcut` per key (application-wide) that calls
`Player.run(action, args)`; `run` resolves macros, validates the arguments with `actions.check_args`, then calls
`a_<action>(*args)`, which talks to mpv through `self.mpv` (a python-mpv `MPV` object). A mouse gesture goes through
`mouse_map` to the same `run`. Skin buttons carry a command id in the skin XML and are mapped to actions too.

## 3. Everyday changes

```bash
# --- A. Rebind or add a key -------------------------------------------------------------------------------
# Edit potluck_player/defaults/hotkeys.json:  { "action": "seek", "args": [10], "keys": ["Shift+Right"] }
# Rules: one key -> one action; same action+args replaces the default; "keys": [] unbinds.
QT_QPA_PLATFORM=offscreen pytest tests/test_config.py -q      # catches duplicate keys and unknown actions

# --- B. Add a new action -----------------------------------------------------------------------------------
# 1) actions.py: add ("my_action", ["number"], "what it does") to the matching _g(group, [...])
# 2) app.py:     def a_my_action(self, value): self.mpv.command("seek", value); self.osd("done")
# 3) (optional) default key in defaults/hotkeys.json
python -m potluck_player --list-actions | grep my_action

# --- C. Rename the app / change the icon (no code) --------------------------------------------------------
# <config folder>/branding.json  { "schema": 1, "app_name": "My Player", "icons": { "app": "icons/app.svg" } }
# For builds: put the same keys in branding.override.json next to pyproject.toml; every build script reads it.
python tools/make_icons.py            # PNG/ICO/ICNS from potluck_player/assets/icon.svg into potluck_player/assets/build/ (needs PySide6 + pillow)

# --- D. Support another extension for double-click ---------------------------------------------------------
# potluck_player/defaults/associations.json (add to a group), then if the MIME name is unusual add it to
# MIME_ALIASES in associations.py, then regenerate what depends on it:
python tools/gen_desktop.py           # packaging/linux/potluck_player.desktop (used by the Nix package)
python tools/gen_iss.py               # Windows installer registry entries (build/windows/registry.iss)
QT_QPA_PLATFORM=offscreen pytest tests -q --ignore=tests/smoke_gui.py --ignore=tests/smoke_cli.py

# --- E. Try a skin without installing it -----------------------------------------------------------------
python -m potluck_player --skin /path/to/MySkin.dsf movie.mkv     # never commit .dsf files (artwork rights)
```

## 4. Debugging tips

```bash
python -m potluck_player --print-config      # the effective merged config; config errors are printed to stderr
python -m potluck_player --renderer sw f.mp4 # software renderer: use when the picture is black/flipped (VMs, some GPUs)
POTLUCK_PLAYER_RENDER=gl python -m potluck_player f.mp4     # force OpenGL
POTLUCK_PLAYER_NO_PROMPT=1 python -m potluck_player         # skip the "make default player?" question
python -m potluck_player --self-test; cat "${TMPDIR:-/tmp}/potluck_player-selftest.txt"   # does Qt + libmpv load?
QT_QPA_PLATFORM=xcb LIBGL_ALWAYS_SOFTWARE=1 xvfb-run -a python tests/smoke_gui.py clip.mp4   # headless GUI run
```

## 5. Build on Linux: AppImage, .deb, .tar.gz

```bash
# What build-linux.sh does:
#   [1] checks python3 >= 3.10, venv, libmpv (searches ldconfig, pkg-config, /usr/lib*, Nix profiles; override with LIBMPV=)
#   [2] packaging/linux/freeze.sh -> common.sh:freeze(): venv .venv-build, `pip install . pyinstaller`, copies libmpv under
#       its real soname, PyInstaller --add-data defaults/assets --add-binary libmpv  ->  dist/potluck_player/
#       then build_appimage.sh (AppDir + AppRun + .desktop + appimagetool), build_deb.sh (dpkg-deb), build_tarball.sh
#   [3] self-test: AppImage --version, frozen app --list-actions, plays a 4 s clip under xvfb for 8 s without crashing
sudo apt install python3 python3-venv libmpv2 curl binutils ffmpeg xvfb     # libmpv1 on Ubuntu 22.04
./build-linux.sh                       # all three; or: ./build-linux.sh appimage | deb | tarball
REFREEZE=1 ./build-linux.sh            # force a fresh PyInstaller bundle (otherwise dist/potluck_player is reused!)
NO_VENV=1 ./build-linux.sh             # use the current Python instead of .venv-build
LIBMPV=/opt/mpv/lib/libmpv.so.2 ./build-linux.sh

# Portable builds must be made on the OLDEST distro you want to support (glibc). Easiest: the container build
./build-linux-container.sh             # Ubuntu 22.04 in docker/podman; build-linux.sh calls it for you on NixOS

# Install + double-click test of the result (simulates a file manager with `gio open`); run per package type:
sudo apt install desktop-file-utils shared-mime-info xdg-utils libglib2.0-bin python3-pil
xvfb-run -a -s "-screen 0 1280x800x24" tests/test_doubleclick.sh appimage
xvfb-run -a -s "-screen 0 1280x800x24" tests/test_doubleclick.sh tarball
sudo -E env "PATH=$PATH" xvfb-run -a -s "-screen 0 1280x800x24" tests/test_doubleclick.sh deb      # dpkg needs root
```

How file association works on Linux (so you can debug it):

```bash
# The launcher (<id>.desktop) lists MimeType=...; the user's defaults live in ~/.config/mimeapps.list.
potluck --register-defaults     # writes ~/.local/share/applications/potluck_player.desktop (unless a package already
                                       # installed one in /usr/share/applications), icons, and mimeapps.list for 34 media types
xdg-mime query default video/mp4       # -> potluck_player.desktop
gio open ~/Videos/some.mkv             # what a file manager does
# AppImage: `./x.AppImage --install` copies itself to ~/.local/bin and registers THAT copy (the mount point of a
# running AppImage disappears on exit, so the launcher must never point inside it).
# .deb: ships /usr/share/applications/potluck_player.desktop; the first start asks "make default?" (or run --register-defaults).
```

## 6. Build on NixOS / Nix

```bash
# Files: flake.nix (package, apps, dev shell, overlay, NixOS + home-manager modules), shell.nix (dev shell), build-nixos.sh
./build-nixos.sh                  # nix build path:.#default, then: --version, --list-actions, --self-test, pytest. Installs NOTHING
./build-nixos.sh install          # nix profile add + potluck --register-defaults (replaces an older install, also the old like_potplayer)
./build-nixos.sh status           # profile entries + `xdg-mime query default video/mp4`
./build-nixos.sh uninstall        # potluck --unregister-defaults, then removes the profile entry (matched via `nix profile list --json`)
./build-nixos.sh run movie.mkv
./build-nixos.sh check            # only the unit tests inside the dev shell
nix build path:.#default -L && ls result/share/applications/    # package + launcher + icons
nix flake check path:.            # evaluates every output

# Why `path:.` ? It ignores git state, so uncommitted files are built. The flake filters dist/, build/, .venv*,
# .working.basic.backup and *.dsf out of the source so they never reach /nix/store.
# The version is read from pyproject.toml: bump it in ONE place.

# What the package does (flake.nix, mkPackage):
#  - buildPythonApplication with setuptools; dependencies pyside6 + python-mpv (nixpkgs attribute `mpv`)
#  - wrapQtAppsHook + a wrapper that sets POTLUCK_PLAYER_LIBMPV and LD_LIBRARY_PATH to nixpkgs' libmpv, and puts yt-dlp in PATH
#  - postInstall installs the .desktop file (Exec rewritten to $out/bin/potluck_player) and icons

# File association on NixOS is declarative. In your configuration:
#   imports = [ inputs.potluck.nixosModules.default ];
#   programs.potluck = { enable = true; defaultForMedia = true; };     # -> xdg.mime.defaultApplications
# home-manager: homeManagerModules.default, same options  (-> xdg.mimeApps.defaultApplications)
# `programs.potluck.package` overrides the package (e.g. an overlay build).
# Imperative alternative: `nix run path:.#register-defaults` (fails if mimeapps.list is a read-only home-manager symlink).

# First real build (on NixOS, Python 3.13) failed in pythonRuntimeDepsCheck; fixed with dontCheckRuntimeDeps.
# If `nix build` fails again: copy the first error. Likely culprits are a renamed nixpkgs attribute (check
# https://search.nixos.org/packages) or a missing Qt plugin (add it to buildInputs). Status: the package was built and
# tested on NixOS; the NixOS / home-manager modules are not yet exercised.
```

## 7. Build on Windows: setup.exe, .msi and portable zip

```powershell
# What build-windows.ps1 does:
#  [1] checks Python >= 3.10, Inno Setup (iscc)               [2] .venv-build, pip install . pyinstaller pillow, tools\make_icons.py (ICO)
#  [3] gets libmpv-2.dll: -LibMpv path, or the newest mpv-dev-x86_64-*.7z of shinchiro/mpv-winbuild-cmake
#      (GitHub API, falling back to the release page; unpacked with tar.exe, else 7-Zip, else the standalone 7zr.exe)
#  [4] PyInstaller --windowed -> dist\potluck_player\potluck.exe, then --self-test and a 6 s "window stays open" test
#  [5] dist\<name>-<ver>-windows-portable.zip (adds portable.flag: settings go to .\data)
#  [6] tools\gen_iss.py -> build\windows\{defines,registry}.iss, then iscc packaging\windows\potluck_player.iss -> *-setup.exe
#  [+] with WiX: tools\gen_wxs.py -> wix build -> dist\<name>-<ver>-x64.msi
winget install Python.Python.3.12 ; winget install JRSoftware.InnoSetup
winget install Microsoft.DotNet.SDK.8 ; dotnet tool install --global wix --version 5.0.2    # only for the .msi (pin the version)
.\build-windows.ps1 -Msi
.\tests\test-installer.ps1 -Msi          # silent install to a temp folder, checks files + registry, uninstalls (admin for -Msi)

# File association on Windows: the installer's [Registry] section (generated from associations.json by tools\regmodel.py)
# creates the ProgID potluck_player.Media, "Open with" entries and Capabilities + RegisteredApplications so the app appears in
# Settings > Default apps. Windows 10/11 never allow a silent default change, so the setup offers to open
# ms-settings:defaultapps. The same entries are written by `potluck.exe --register-defaults`
# (tests\test_windows_registry.py checks that both produce identical keys).
Get-ItemProperty HKCU:\Software\Classes\potluck_player.Media\shell\open\command

# Signing (optional): set WIN_SIGN_PFX and WIN_SIGN_PASSWORD, needs signtool from the Windows SDK. Unsigned builds show SmartScreen.
# Windows installers cannot be built on Linux/NixOS (PyInstaller builds only for the OS it runs on): use a PC or the GitHub workflow.
```

## 8. Continuous integration and releases

```bash
# .github/workflows/build.yml
#   every push / PR:  tests -> linux (build + install tests) -> windows (build + installer test) -> nix -> macos (allowed to fail)
#   manual:           GitHub > Actions > build > Run workflow       (downloads artifacts without a release)
#   tag v*:           also publishes a release with every package and SHA256SUMS

# Cut a release:
#   1. bump the version in ONE place:  pyproject.toml   (flake.nix, tools/brand.py and the installers read it)
#   2. update README.md / PRD.md status if behaviour changed
git commit -am "release 0.5.0" && git tag v0.5.0 && git push && git push --tags

# The workflow has not run on GitHub yet; the first run is a test of the workflow itself. Typical first-run fixes:
#   - windows job: Inno Setup path (the job appends %ProgramFiles(x86)%\Inno Setup 6 to PATH), WiX version pin
#   - linux job:   package names on the runner image (libmpv1 on ubuntu-22.04)
#   - nix job:     first build downloads Qt; allow time
```

## 9. Troubleshooting

| Symptom | Cause and fix |
|---|---|
| `libmpv was not found` while building | install it (`libmpv2`; `libmpv1` on Ubuntu 22.04; `mpv-libs` on Fedora), or `LIBMPV=/path/libmpv.so.2 ./build-linux.sh`, or use `./build-linux-container.sh` |
| Build changes do not show up in the AppImage | the old bundle is reused: `REFREEZE=1 ./build-linux.sh` |
| AppImage will not start on Ubuntu 22.04+ | `sudo apt install libfuse2`, or run with `APPIMAGE_EXTRACT_AND_RUN=1`, or use the .deb / .tar.gz |
| File manager still opens another app | that desktop keeps its own choice: right-click a file > Open With > potluck_player > *Set as default* |
| Black or flipped picture | `--renderer sw`; report the GPU and driver |
| NixOS: `build-linux.sh` runs a container | intended; portable bundles cannot be built against /nix/store. Enable podman: `virtualisation.podman.enable = true;` |
| PowerShell: running scripts is disabled | `powershell -ExecutionPolicy Bypass -File .\build-windows.ps1` |
| `Could not find an mpv-dev-x86_64 archive` | GitHub rate limit or layout change: download `libmpv-2.dll` yourself, pass `-LibMpv` (set `GITHUB_TOKEN` to avoid the limit) |
| WiX errors about EULA or version | pin `--version 5.0.2` as above; newer WiX majors need an extra acceptance step |
| `PyInstaller: Python shared library (libpython3.X.so.1.0) was not found` | Debian/Ubuntu keep it in a separate package: `sudo apt install libpython3-dev`. The container build now installs `libpython3.X` itself, and `build-linux.sh` checks for it before freezing |
| Windows: `BCJ2 filter is not supported by py7zr` | fixed: the script now unpacks with tar.exe, 7-Zip or 7zr.exe. If all fail: `winget install 7zip.7zip`, or pass `-LibMpv path\libmpv-2.dll` |
| `.desktop` test fails | run `python tools/gen_desktop.py` and commit the result |
| Nix: `pyside6-essentials not installed`, `python-mpv not installed` (pythonRuntimeDepsCheck) | pip names in `pyproject.toml` differ from nixpkgs' (`pyside6`, `mpv`); the flake sets `dontCheckRuntimeDeps = true` (fixed after the first real build) |
| Nix: `Cannot load libcuda.so.1` | NixOS keeps GPU drivers in `/run/opengl-driver/lib`; the dev shell and the package wrapper now put it on `LD_LIBRARY_PATH`. The message itself is harmless without an NVIDIA driver |

## 10. What has been verified (and what has not)

| Area | Verified how |
|---|---|
| Linux AppImage, .deb, tar.gz | built from scratch on Ubuntu 24.04; install, `desktop-file-validate`, 34 default MIME types, `gio open` plays with a visible picture, single instance, uninstall: all pass |
| Unit tests | 14 pass with PySide6 (13 without it) |
| Nix package, shell.nix | **built on NixOS** (Python 3.14, PySide6 6.12.0, mpv 0.42.0): self-test, 14 unit tests and `--register-defaults` (34 types) pass; NixOS/home-manager modules and real double-click not yet tested |
| Windows scripts | PowerShell parses; the libmpv archive (BCJ2-compressed: py7zr cannot open it) was extracted with bsdtar and 7-Zip, and the PowerShell extraction function was run against it through its tar and 7-Zip branches; the 7zr.exe download branch is untested; `.iss`/`.wxs` generated and XML well-formed; **not run on Windows** |
| CI workflow | YAML valid; **not run on GitHub** |

## 11. Publish in nixpkgs (so other NixOS users can `nix-env -iA` / `environment.systemPackages` it)

```bash
# Until it is in nixpkgs, everybody can already use this repo directly (no PR needed):
nix run github:mgeekin/potluckplayer.mgeek.in                  # try
nix profile add github:mgeekin/potluckplayer.mgeek.in          # install;  or add the flake input + nixosModules.default (README)

# ---- What nixpkgs needs before it will merge a package ------------------------------------------------------
#  1. A LICENSE. The project has none yet: choose one first (libmpv builds are GPL, PySide6 is LGPL; GPL-3.0-or-later fits),
#     add the LICENSE file, set it in pyproject.toml and in meta.license. Without one, nixpkgs can only carry it as unfree.
#  2. A tagged GitHub release (v0.4.0 ...). nixpkgs fetches the tag, it does not build from your working tree.
#  3. No third-party artwork in the source tree (skins/*.dsf is git-ignored and never packaged: fine).
#  4. A maintainer entry for you (maintainers/maintainer-list.nix) and willingness to answer issues about the package.
#  5. Reasonable notability (nixpkgs asks for some real use: stars, users, a release history). Alpha is acceptable.

# ---- Steps -----------------------------------------------------------------------------------------------------
git clone https://github.com/YOU/nixpkgs && cd nixpkgs                  # your fork of NixOS/nixpkgs
git switch -c potluck-player-init origin/master
mkdir -p pkgs/by-name/po/potluck-player                                 # by-name: first two letters of the attribute
cp /path/to/potluck_player/packaging/nixpkgs/package.nix pkgs/by-name/po/potluck-player/package.nix

# 1) maintainer: add `YOU = { email = ...; github = "YOU"; githubId = <id>; name = "..."; };` to maintainers/maintainer-list.nix
#    (alphabetical), commit it on its own:  git commit -m "maintainers: add YOU"
# 2) fill the TODOs in package.nix: owner, license, maintainers = with lib.maintainers; [ YOU ];
# 3) get the source hash: leave hash = lib.fakeHash, build, copy the "got: sha256-..." value into the file
nix-build -A potluck-player
./result/bin/potluck --version && ./result/bin/potluck --self-test
# 4) review tooling used by nixpkgs maintainers
nix run nixpkgs#nixpkgs-review -- wip                                   # builds and tests the change
nix fmt                                                                 # formats with nixfmt
# 5) commit message format is "<attribute>: <action>"
git add pkgs/by-name/po/potluck-player/package.nix && git commit -m "potluck-player: init at 0.4.0"
git push -u origin potluck-player-init
# 6) open the PR against NixOS/nixpkgs, fill in the template (tick "tested on NixOS", built with sandbox on),
#    wait for the ofborg bot and a reviewer; typical requests: pin the license, drop dontCheckRuntimeDeps in favour of
#    pythonRemoveDeps, add a passthru test. Later releases: `nix-update potluck-player` (passthru.updateScript is set).

# Nothing to merge into nixpkgs for the NixOS/home-manager *modules* in this flake: nixpkgs would need a separate
# nixos/modules/programs/potluck-player.nix. A plain package is enough; users then write
#   environment.systemPackages = [ pkgs.potluck-player ];
#   xdg.mime.defaultApplications = { "video/mp4" = "potluck_player.desktop"; };   # or use the flake module for the full list
# Alternative with no review wait: publish on NUR (github.com/nix-community/NUR): same package.nix in your own repo.
```

## 12. How popups are themed, and the hover tab (for contributors)

```bash
# Skin -> Qt colours:  dsfskin.Skin.theme() samples the skin's own artwork:
#   background = most common opaque pixel of the control-bar art, accent = its most vivid pixel,
#   text = the pixel a skin <Label ColorX/ColorY> points at (the VFD digit colour); others are mixes of those.
# app.py: Player.apply_theme(skin) -> make_qss(theme) -> Player.setStyleSheet(...), so every child widget and dialog
#   (playlist, control panel, equalizer, preferences, bookmarks, menus, tooltips) follows the skin. Default (Qt) skin = DEFAULT_THEME.
# New popup? Create it as QDialog(self) (parent = the Player) and it is themed automatically; never call setStyleSheet on it.
python - <<'PY'    # print the palette a skin produces
from potluck_player import dsfskin; print(dsfskin.Skin("skins/YourSkin.dsf").theme())
PY

# Playlist tab: dsfskin.PlaylistTab is a child of the video widget, 16x76 px at its right edge, hidden until the pointer
#   enters that zone. Sprites come from the skin's own <Button CmdID=CMD_ATTACH_WINDOW_OPEN / CMD_PLAYLIST_WINDOW_CLOSE>
#   entries (states: 0 normal, 1 hover, 2 pressed). Position: Player.place_plist_tab() (on view resize and on toggle).
# Offscreen screenshot of the whole UI for review (no display needed):
QT_QPA_PLATFORM=offscreen python - <<'PY'
import tempfile; from PySide6.QtWidgets import QApplication; from potluck_player import config, app
q = QApplication([]); w = app.Player(config.Config(tempfile.mkdtemp()), None, "sw"); w.show(); q.processEvents(); w.grab().save("/tmp/ui.png")
PY
```

## 13. Branding, icons and licence headers

```bash
# Logo: potluck_player/assets/icon.svg is the master (original artwork, GPL-3.0-or-later). Regenerate the PNGs and installer icons:
python tools/make_icons.py                       # PNG/ICO/ICNS into potluck_player/assets/build/ (needs PySide6 + pillow)
# the two PNGs shipped in the package (icon-48.png, icon-256.png) are rendered from the SVG with QSvgRenderer (see git history)

# Icons of the plain skin: potluck_player/icons.py draws them with QPainter (play, pause, stop, prev, next, open, volume, mute,
# fullscreen, playlist, slim). Add one: write its shape in icons._draw(), add the name to NAMES, map a QStyle.SP_* to it in
# Player._ICON_NAME. A user can override any of them: branding.json  "icons": { "ui": { "play": "icons/play.svg" } }.

# Built-in skin "Potluck VFD": potluck_player/defaultskin.py draws Main.png + VideoSkin.xml in memory (original art). The accent is a
# parameter: Player.set_accent() regenerates it live (Preferences > Appearance). Skin loader contract = what dsfskin.py reads from the XML.
# Personal re-colour of a third-party skin (not for redistribution without the author's permission):
python tools/rebrand_skin.py skins/SomeSkin.dsf --name Violet --accent "#8b5cf6" --title "My Player"
#   logo button = Main.png (0,58), 3 states of 30x16; splash = Logo.bmp / Prepare.bmp (400x300); colours = hue remap of saturated pixels
#   default skin name = branding.json "default_skin" ("Potluck VFD" is always available; a missing named file -> built-in look, no error)

# Licence headers: every .py file starts with
#   # SPDX-License-Identifier: GPL-3.0-or-later
#   # Copyright (C) 2026 Prateek Raj Gautam <prateekrajgautam@gmail.com>
# New files get the same two lines. Author/maintainer metadata: pyproject.toml, branding.json (About box), packaging/nixpkgs/.
```

## 14. The website (GitHub Pages)

```bash
# Files: docs/index.html, docs/assets/{style.css,site.js,logo.svg,icon-256.png,og.png}, docs/assets/shots/*.webp,
#        docs/404.html, docs/robots.txt, docs/.nojekyll (tells Pages not to run Jekyll). No build step, no external requests.
# Preview locally (any static server, or just open the file):
python3 -m http.server -d docs 8000            # http://localhost:8000
# Publish: push to GitHub, then Settings > Pages > "Deploy from a branch" > branch main, folder /docs
git add docs && git commit -m "website" && git push
#   the site lives at https://<user>.github.io/<repo>/   (paths in the HTML are relative, so a repo name change is fine)
# Replace the placeholders if your account or repo name differs: grep -rn "prateekrajgautam" docs/

# Accent picker: docs/assets/site.js sets the CSS variable --accent and swaps docs/assets/shots/hero-<name>.webp.
# New screenshots (real ones, rendered offscreen from the app): see the script idea in section 12 (Player.grab()), then
python3 -c "from PIL import Image; Image.open('shot.png').convert('RGB').save('docs/assets/shots/hero-violet.webp','WEBP',quality=86)"
# Social preview image: docs/assets/og.png (1200x630). Update the <meta property="og:*"> tags in index.html if the URL changes.
```

## 15. Download links, releases and the custom domain

```bash
# Addresses
#   source:   https://github.com/mgeekin/potluckplayer.mgeek.in
#   website:  https://potluckplayer.mgeek.in/        (GitHub Pages from /docs; docs/CNAME holds the domain)
# DNS for the domain (at the DNS provider of mgeek.in):  CNAME  potluckplayer  ->  mgeekin.github.io
# GitHub: Settings > Pages > Source "Deploy from a branch", branch main, folder /docs, Custom domain potluckplayer.mgeek.in, "Enforce HTTPS"

# What happens after every build (job `publish` in .github/workflows/build.yml; only on pushes, not pull requests):
#   push to main  -> the files go to the pre-release "nightly" (deleted and recreated, so the URLs stay the same)
#   push of v*    -> a normal release for that tag (created, or the files are uploaded to it)
#   then tools/update_artifacts.py writes docs/artifacts.json and the table in README.md, and the workflow commits both with "[skip ci]"
# docs/artifacts.json: { schema, version, tag, updated, release_url, releases_url, latest_url, artifacts: [ {id, platform, label, file, size, sha256, url} ] }
#   URLs are https://github.com/mgeekin/potluckplayer.mgeek.in/releases/download/<tag>/<file>

# The website (docs/assets/site.js) turns artifacts.json into download buttons. If the file is empty, broken, missing or unreachable it keeps
# two fixed buttons: "Latest release" and "All releases". README keeps a permanent link to the release page next to its table, so if the table
# cannot be updated (for instance the workflow cannot push to a protected main branch) the release page is the answer.
# A protected main branch? Allow "github-actions[bot]" to bypass, or let the workflow open a pull request instead of pushing.

# Try it by hand with any folder of built files:
python3 tools/update_artifacts.py dist --tag v0.4.0            # rewrites docs/artifacts.json and the README table
python3 tools/update_artifacts.py dist --tag nightly --no-hash # faster, no SHA-256
# Manual workflow runs (Actions > build > Run workflow) only keep workflow artifacts; they do not publish a release.
# Note: tag builds check out the default branch to commit the links, so the tag must be reachable from it.
```
