# AGENTS.md

**Purpose**: a map for AI agents and new developers. Read this first, then open only the files you need.
**Last verified against**: repo at v0.4.0 (`pyproject.toml`), 14 unit tests passing. Linux AppImage/.deb/.tar.gz were built and install-tested on Ubuntu 24.04. Nix, Windows, macOS, GPU and Wayland paths were **not** run (see `developer_tutorial.md`, section 10).

## 1. Project overview
- **Name**: `potluck_player` (Python package, config folder, app id); the **command is `potluck`** (`[project.scripts]`, `associations.COMMAND`, PyInstaller `--name potluck`). Display name: **Potluck Player** (older working names `like_potplayer` / "PotLinux" survive only in `PRD V0.1.md`).
- **Stack**: Python 3.10+, PySide6 (Qt 6), libmpv (via python-mpv + `_libmpv.py` loader), PyInstaller, Inno Setup / WiX, Nix flake.
- **Core idea**: a PotPlayer clone for Linux/macOS/Windows where hotkeys, mouse, branding, associations and macros are JSON, and the window look comes from a real PotPlayer `.dsf` skin.
- **Docs**: `README.md` (users + per-platform build), `developer_tutorial.md` (how it works, build/release/troubleshooting), `SKILLS.md` (recipes), `PRD.md` (requirements v0.6). `PRD V0.1.md` is a superseded v0.3 draft; do not edit it.

## 2. Directory structure

```text
/                         build entry points + metadata
  build-linux.sh          AppImage / .deb / .tar.gz (detects NixOS -> container build)
  build-linux-container.sh  same, inside docker/podman (Ubuntu 22.04)
  build-nixos.sh          nix build / install / run / check
  build-windows.ps1       PyInstaller + Inno Setup (+ WiX .msi)
  flake.nix, shell.nix    Nix package + NixOS/home-manager modules (defaultForMedia), dev shell (never starts the app)
  pyproject.toml          single version string (0.4.0) and dependencies
potluck_player/           the package
  app.py        1100+ lines. Player (QWidget main window), ClickSlider, all a_<action> methods,
                context_menu, a_preferences, fullscreen overlay logic, hotkey/mouse wiring
  video.py      MpvGLWidget (OpenGL), MpvSoftWidget (software), make_view(), gl_is_software()
  dsfskin.py    Skin (zip+XML loader), AdvBar, TitleBar, Border, PlainTitleBar
  actions.py    action registry `_A` (id -> group, argspec, description), macros, check_args()
  config.py     Config: layered JSON load/merge/validate, config_dir(), skin_dirs(), save_hotkeys()
  cli.py        argparse, --self-test, single-instance QLocalServer/QLocalSocket
  associations.py  file-association logic per OS (desktop entry, mimeapps, registry, macOS hints)
  _libmpv.py    locates/loads libmpv (env POTLUCK_PLAYER_LIBMPV)
  skinformats/  other players' skins: model.py (AudioSkin/Gadget), jetaudio.py (.jsk), winamp.py (.wsz), potluckaudio.py (built-in original
                audio skins: Potluck Audio and the slim Potluck Bar), audiowindow.py (AudioSkinWindow: frameless window that draws a model and drives the Player), __init__.py (dispatcher)
  icons.py      built-in vector icon set (QPainter) for the plain skin; theme-coloured, HiDPI-safe
  defaultskin.py  the built-in ORIGINAL skin "Potluck VFD": sprites drawn in code into an in-memory .dsf; accent is a parameter
  defaults/     hotkeys.json, mouse.json, branding.json, associations.json
  assets/       icon.svg
docs/           static website for GitHub Pages (index.html, assets/style.css, assets/site.js, assets/shots/*.webp); relative paths, no build step
packaging/      linux/ (AppImage, deb, tarball, freeze, find_libmpv), windows/potluck_player.iss,
                macos/build.sh, entry.py (PyInstaller entry)
tools/          update_artifacts.py (after each CI build: writes docs/artifacts.json + the README download table from the built files),
                inspect_jsk.py (reads JetAudio .jsk skins: OLE2 + MAIN.JSB bitmap bundle + MAIN.JSC script; format documented in its docstring),
                brand.py, make_icons.py, gen_iss.py, gen_wxs.py, regmodel.py (registry model shared by both generators),
                gen_desktop.py (regenerates packaging/linux/potluck_player.desktop from associations.json; a test checks it),
                rebrand_skin.py (personal re-colour/re-logo of a third-party .dsf; needs PySide6 + Pillow),
                gen_desktop.py (regenerates packaging/linux/potluck_player.desktop; a test keeps it in sync)
.github/workflows/build.yml   CI: tests, Linux, Windows, Nix, macOS, release on v* tags
tests/          test_config.py, test_windows_registry.py (pytest, no display)
                smoke_cli.py, smoke_gui.py, test_doubleclick.sh, test-installer.ps1 (need display / OS)
skins/          README.txt and the user's own .dsf (artwork is never bundled in releases)
.working.basic.backup/  legacy single-file prototype (potlinux.py). Ignore; do not import from it.
```

CI (`build.yml`) is written but has not run on GitHub yet; treat its first run as a test of the workflow.

Project files at the root: `LICENSE` (GPL-3.0-or-later), `BRANDING.md` (name options, story, license rationale, rename checklist), `THIRD_PARTY.md`.

## 3. Key files and where to look
| Task area | File and symbol |
| --- | --- |
| Main window, input, behavior | `app.py`: `Player`, `on_mouse_move`, `run`, `do`, `_adjust`, `a_*` |
| Hotkey wiring | `app.py` around the `QShortcut` loop (`Qt.ApplicationShortcut`), builds from `cfg.hotkeys`; duplicates are reported into `cfg.errors` |
| Mouse wiring | `app.py` `mouse_map` (built from `cfg.mouse`); skin-side clicks in `dsfskin.py` (`AdvBar`, `TitleBar`) |
| Fullscreen | `app.py`: `enter_fs`, `leave_fs`, `place_overlay`, `hide_idle` |
| Skin on/off | `app.py`: `a_toggle_chrome` (no-op in fullscreen or with no skin) |
| Popup theming | `dsfskin.Skin.theme()` -> `app.make_qss` / `Player.apply_theme`; one stylesheet on `Player` themes every child widget and dialog (`DEFAULT_THEME` without a skin) |
| Playlist tab on the right edge | `dsfskin.PlaylistTab` (child of the video widget), `Player.place_plist_tab`, sprites found in `Skin.__init__` (`plist_open`, `plist_close`) |
| Equalizer window (F7) | `app.py`: `a_equalizer`, `_eq_apply`, `EQ_BANDS`, gains in QSettings `eq_gains` |
| Preferences (F5) | `app.py`: `a_preferences` (tabs: Keyboard, Skins, Files and config) |
| Skin loading and switching | `dsfskin.Skin`, `app.py`: `set_skin_by_name`, `_install_chrome`, `discover_skins`, `a_skin_next` |
| Defaults | `defaults/hotkeys.json` (about 500 lines, pretty-printed), `mouse.json` (4 bindings), `branding.json`, `associations.json` |
| Action list | `potluck --list-actions` or `actions.py` |

## 4. Conventions
- Every action `foo` is `("foo", argspec, description)` in `actions.py` **and** a method `a_foo(self, *args)` in `Player`. An action missing from either side is a bug.
- A hotkey binding replaces a default with the same `action` + `args`; an empty `keys` list unbinds it. Key names are `QKeySequence` text.
- Config precedence: built-in defaults < user files < `--config DIR` / `$POTLUCK_PLAYER_CONFIG`.
- `app_id` (settings identity) is separate from `app_name` (display). Never derive paths from the display name.
- Every new `.py` file starts with the two SPDX/copyright lines used elsewhere (`GPL-3.0-or-later`, Prateek Raj Gautam). Author and maintainer: Prateek Raj Gautam <prateekrajgautam@gmail.com>.
- Skin artwork is never committed or bundled. Do not add `.dsf` files to release packaging.
- `hotkeys.json` defaults must stay conflict-free: the app reports `'X' is bound to both A and B` at startup.

## 5. Known drift and gotchas (found in the latest review)
- Nix: `shell.nix` must never start the app in `shellHook`; the flake filters `dist/ build/ .venv* *.dsf` out of the store, and the version comes from `pyproject.toml`.
- The packaged `.desktop` file is generated: after changing `defaults/associations.json` run `python tools/gen_desktop.py` (a test fails otherwise).
- `Q` = `image_reset`, `Z` = `speed_reset`, `F7` = `equalizer` (fixed 0.7, tests in `tests/test_config.py`). New popups must be `QDialog(self)` so they inherit the skin theme; do not set per-widget colours.
- nixpkgs: draft in `packaging/nixpkgs/package.nix`, steps in `developer_tutorial.md` section 11. Blocked on a license decision.
- In fullscreen, `enter_fs` hides `self.chrome` (title bar and borders) and only the bottom controls are revealed on mouse move. Top reveal is not implemented.
- `leave_fs` re-shows all chrome even if the user had hidden it with `toggle_chrome` before entering fullscreen.
- The context menu has a Skin submenu but no "Skin on/off" item; recovery relies on `Ctrl+Shift+S` or right-clicking the video.
- `file_navigator` (F12) is not in the registry. `mouse.json` ships only click, double, wheel up/down although the engine supports more gestures.

## 6. Verify your change
```bash
# fast, no display needed (also install PySide6-Essentials python-mpv, or the duplicate-hotkey test is skipped)
pip install pytest && pytest tests/test_config.py tests/test_windows_registry.py
python -m potluck_player --list-actions           # new actions must show here
python -m potluck_player --print-config           # effective merged config
# GUI smoke (Linux): QT_QPA_PLATFORM=xcb LIBGL_ALWAYS_SOFTWARE=1 xvfb-run -a python tests/smoke_gui.py clip.mp4
```

## 7. Common agent workflows
See `SKILLS.md` for step-by-step recipes (hotkeys, fullscreen overlay, preferences, builds, new actions, docs sync).
Quick pointers: new hotkey -> `defaults/hotkeys.json` (+ `actions.py` and `app.py` if the action is new); UI behavior -> `app.py`; skin rendering -> `dsfskin.py`; packaging -> `packaging/` and the root build scripts.
