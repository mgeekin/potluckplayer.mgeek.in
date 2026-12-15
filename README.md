# Potluck Player

*Bring your own skin. A skinnable media player for Linux, Windows and macOS, inspired by KMPlayer and Daum PotPlayer.*

![status](https://img.shields.io/badge/status-alpha-orange) ![platforms](https://img.shields.io/badge/platforms-Linux%20%7C%20NixOS%20%7C%20Windows-blue) ![license](https://img.shields.io/badge/license-GPL--3.0--or--later-green)

## Why this exists
I loved Daum PotPlayer on Windows. When I moved to Linux I kept missing it: its keyboard-driven workflow, its skins and the
"advanced control" bar are not available on Linux or macOS. So I decided to build the player I was missing, for every operating
system, on top of **mpv**. It loads the **original Daum PotPlayer skins (`.dsf`)**, so the look many of us grew up with works
everywhere, and it is free software so anyone can fix it, extend it and share it. *(Prateek Raj Gautam, author and maintainer)*

Built with Python, **PySide6 (Qt 6)** and **libmpv**, so it plays whatever mpv plays (web URLs through yt-dlp).
Independent project, not affiliated with Kakao/Daum or the KMPlayer owners. Skin artwork belongs to its authors and is never bundled.

**Contents:** [Features](#features) · [Install](#install) · [Build from source](#build-from-source) · [Default player](#default-player-for-media-files-double-click) · [Configuration](#configuration) · [Skins](#skins) · [Command line](#command-line) · [Testing and CI](#testing-and-ci) · [Status](#status) · [Contributing](#contributing) · [Author and license](#author-and-license)

## Features
- PotPlayer-style keys (F1-F7, `C`/`X` speed, `F`/`D` frame step, `[` `]` A-B repeat, bookmarks...) and mouse actions
- Loads real PotPlayer `.dsf` skins, switch live from the right-click menu or `Ctrl+Alt+S`; built-in plain skin with its own vector icon set
- Original built-in skin (**Potluck VFD**) with a configurable accent colour; optional `tools/rebrand_skin.py` to re-colour a skin of your own
- Everything user-facing is JSON: hotkeys, mouse, app name, icons, file associations, macros
- In-app keyboard editor (F5), bookmark list (H), playlist save/load, 10-band equalizer (F7), slim (audio) mode, fullscreen with floating controls
- Playlist, equalizer, control panel, dialogs and menus take their colours from the loaded skin; a playlist tab appears when you move the mouse to the right edge of the picture
- Single instance: opening a file while the player runs sends it to the running window
- One-step install and "default player" registration on Linux, NixOS and Windows

## Install

### Downloads
<!-- ARTIFACTS:START -->
Latest build: see the **[latest release](https://github.com/mgeekin/potluckplayer.mgeek.in/releases/latest)** or **[all releases](https://github.com/mgeekin/potluckplayer.mgeek.in/releases)**. This table is filled in by CI after each build.
<!-- ARTIFACTS:END -->

Website: **https://potluckplayer.mgeek.in/** (also has these as buttons). If this table ever looks out of date, the release page above is always current.


| Platform | Get it | Install | Remove |
|---|---|---|---|
| Linux, any distro | `potluck_player-<ver>-<arch>.AppImage` | `chmod +x *.AppImage && ./*.AppImage --install` (Ubuntu 22.04+: `sudo apt install libfuse2` first) | `potluck --uninstall` |
| Debian, Ubuntu, Mint | `potluck-player_<ver>_amd64.deb` | `sudo apt install ./potluck-player_*.deb`, then start it once and answer "Yes" to the default-player question (or run `potluck --register-defaults`) | `sudo apt remove potluck-player` |
| Linux, no root, no FUSE | `potluck_player-<ver>-linux-<arch>.tar.gz` | `tar xzf *.tar.gz && cd potluck_player-*/ && ./install.sh` | `./install.sh --uninstall` |
| NixOS / Nix | this repo's flake | `./build-nixos.sh install` or the module below | `./build-nixos.sh uninstall`, or remove the module from your config |
| Windows 10/11 | `potluck_player-<ver>-setup.exe`, `.msi` or `-windows-portable.zip` | run the setup (per-user, no admin). MSI: `msiexec /i *.msi /qn` (admin). Portable: unzip, run | Settings > Apps, or `msiexec /x` |

Prebuilt files come from the [Releases](../../releases) page or from the artifacts of the **build** workflow (Actions tab). Windows SmartScreen may warn "unknown publisher" for unsigned installers: *More info > Run anyway*.

## Build from source

Full detail, troubleshooting and the release process are in **[developer_tutorial.md](developer_tutorial.md)**. Short version:

### Linux: AppImage, .deb and tar.gz
```bash
# 1. prerequisites (once). libmpv is bundled into the result, users do NOT need mpv installed.
sudo apt install python3 python3-venv libmpv2 curl binutils     # Ubuntu 22.04 / Mint 21 / Debian 11: libmpv1
# sudo dnf install python3 mpv-libs curl binutils               # Fedora (RPM Fusion)
# sudo pacman -S python mpv curl binutils                       # Arch

# 2. build (first run downloads Qt, PyInstaller and appimagetool; several minutes). Output: ./dist
./build-linux.sh                    # AppImage + .deb (if dpkg exists) + .tar.gz
./build-linux.sh appimage           # or only one of: appimage | deb | tarball

# 3. no root, odd distro or NixOS? build inside Ubuntu 22.04 in a container instead
./build-linux-container.sh          # needs docker or podman
```
Build on the oldest distro you want to support (the bundle uses that system's glibc). Options: `NO_VENV=1`, `REFREEZE=1`, `LIBMPV=/path/libmpv.so.2`.

### NixOS / Nix
```bash
./build-nixos.sh                    # build + test only: installs and registers NOTHING, prints what to run next
./build-nixos.sh install            # build, test, install into your profile, register as the default media player
./build-nixos.sh status             # what is installed, and which app opens video/mp4
./build-nixos.sh uninstall          # unregister the default player and remove it from your profile (old like_potplayer too)
./build-nixos.sh run movie.mkv      # build and play without installing
nix run path:.#potluck -- movie.mkv   # without the script (the command is `potluck`)
nix develop path:.                  # dev shell (same as `nix-shell`)
```
Declarative install with this repo as a flake input (recommended on NixOS). A draft for submitting it to nixpkgs is in `packaging/nixpkgs/package.nix`; the steps are in [developer_tutorial.md](developer_tutorial.md#11-publish-in-nixpkgs-so-other-nixos-users-can-nix-env--ia--environmentsystempackages-it).

```nix
# flake.nix of your system
inputs.potluck.url = "github:mgeekin/potluckplayer.mgeek.in";      # or "path:/home/you/src/potluck_player"

# NixOS configuration
imports = [ inputs.potluck.nixosModules.default ];
programs.potluck = { enable = true; defaultForMedia = true; };

# or home-manager (same options)
imports = [ inputs.potluck.homeManagerModules.default ];
programs.potluck = { enable = true; defaultForMedia = true; };
```
`defaultForMedia` writes the default-application entries for video and audio types (`xdg.mime.defaultApplications` on NixOS, `xdg.mimeApps` in home-manager). Portable AppImage/.deb files cannot be built directly on NixOS (they would point at `/nix/store`), which is why `./build-linux.sh` switches to the container build there.

### Windows: setup.exe, .msi and portable zip
Windows installers cannot be built from Linux or NixOS; use a Windows machine or the GitHub workflow.
```powershell
# 1. prerequisites, once (PowerShell)
winget install Python.Python.3.12
winget install JRSoftware.InnoSetup
winget install Microsoft.DotNet.SDK.8                 # only for the .msi
dotnet tool install --global wix --version 5.0.2      # only for the .msi (reopen PowerShell afterwards)

# 2. build into .\dist (first run downloads libmpv ~30 MB, Qt and PyInstaller; several minutes)
.\build-windows.ps1 -Msi            # -Msi = also the .msi; -NoMsi skips it; -SkipInstaller = portable zip only
#    scripts blocked?  powershell -ExecutionPolicy Bypass -File .\build-windows.ps1
#    own libmpv:        .\build-windows.ps1 -LibMpv C:\libs\libmpv-2.dll

# 3. check what was built: silent install, file-association keys, start-up test, uninstall
.\tests\test-installer.ps1 -Msi     # open PowerShell as Administrator when -Msi is used
```
libmpv comes from [shinchiro/mpv-winbuild-cmake](https://github.com/shinchiro/mpv-winbuild-cmake) (a GPL build, see [License](#license)). To sign, set `WIN_SIGN_PFX` and `WIN_SIGN_PASSWORD` (needs `signtool`).

### macOS (experimental) and running from source
```bash
brew install mpv                                    # libmpv
python -m venv .venv && . .venv/bin/activate        # Windows: .venv\Scripts\activate (put libmpv-2.dll next to the program or set POTLUCK_PLAYER_LIBMPV)
pip install .
potluck ~/Videos/movie.mkv                   # or: python -m potluck_player file...
packaging/macos/build.sh                            # .app + .dmg (SIGN_ID / NOTARY_PROFILE enable signing); never run by the maintainers yet
```

## Default player for media files (double-click)
```bash
potluck --register-defaults        # or F5 > Files and config > Register
potluck --unregister-defaults
```
| OS | What happens | Limit |
|---|---|---|
| Linux | writes a `.desktop` launcher and `mimeapps.list` entries (per user); the AppImage `--install` and tar.gz `install.sh` do this for you | some desktops want one confirmation in their own settings (right-click a file > Open With > potluck_player > *Set as default*) |
| NixOS | `programs.potluck.defaultForMedia = true` (flake module) | declarative only; per-user `--register-defaults` fails on a read-only home-manager `mimeapps.list` |
| Windows | the installer registers the ProgID and "Default apps" capabilities for the extensions in `associations.json` | Windows does not let installers pick the default silently: confirm once in *Settings > Default apps* (the installer offers to open it) |
| macOS | prints the Finder steps (or uses `duti`) | no supported silent change |

Check on Linux: `xdg-mime query default video/mp4` should print `potluck_player.desktop`; `gio open file.mkv` is the call a file manager makes. Windows: `potluck.exe --self-test` writes `%TEMP%\potluck_player-selftest.txt` (exit code 0 = ok). If the picture is black or glitchy, try `--renderer sw`.

## Configuration
All JSON, all optional. Order: built-in defaults < your files < `--config DIR` / `$POTLUCK_PLAYER_CONFIG`. Mistakes are reported with file and line and the defaults keep working. `potluck --print-config` shows the merged result, `--list-actions` every action id, `--reload` (or `Ctrl+Alt+R`) reloads a running player.

| OS | Config folder |
|---|---|
| Linux / NixOS | `~/.config/potluck_player/` |
| Windows | `%APPDATA%\potluck_player\` |
| macOS | `~/Library/Application Support/potluck_player/` |
| Portable | an empty file `portable.flag` next to the program -> `./data/` |

| File | Controls |
|---|---|
| `hotkeys.json` | key -> action bindings |
| `mouse.json` | mouse gestures -> actions |
| `branding.json` | app name, window-title format, icons, default skin |
| `associations.json` | which extensions are registered as default player |
| `settings.json` | window size and position, default volume (55), resume and history, hardware decoding, always-on-top, playlist at start, control box size |
| `commands.json` | your own macros (sequences of actions) |
| `skins/*.dsf` | skins |

```json
{ "schema": 1,
  "bindings": [
    { "action": "toggle_pause", "keys": ["Space", "K"] },
    { "action": "seek", "args": [-10], "keys": ["J"] },
    { "action": "toggle_eq", "keys": [] }
  ] }
```
A binding replaces the default with the same `action` + `args`; an empty `keys` list unbinds it. Key names are Qt's (`Ctrl+Shift+E`, `PgUp`, `F6`). The same editor is in **F5 > Keyboard**. Defaults: `potluck_player/defaults/hotkeys.json`.

| Keys | Action |
|---|---|
| Space / Enter / Esc | Play-pause / fullscreen / leave fullscreen |
| Left, Right / Ctrl+Left, Ctrl+Right | Seek 5 s / 30 s |
| Up, Down / M | Volume / mute |
| C, X | Speed + / - |
| Z | Toggle between the current speed and 1x |
| Delete / Shift+Delete | Move the last played file to the trash / delete it permanently (asks first) |
| Q | Reset brightness, contrast, saturation, gamma and hue |
| F, D | Next / previous frame |
| PgUp, PgDn / Backspace / G | Previous, next file / restart / go to time |
| `[` `]` `\` | A-B repeat start / end / on-off |
| P, H | Add bookmark / bookmark list |
| `<` `>` `/` | Subtitle sync -0.5 s / +0.5 s / reset |
| L, A | Subtitle / audio track menu |
| Ctrl+E, Ctrl+C | Screenshot to file / clipboard |
| Ctrl+Z, Ctrl+V, J | Mirror / flip / aspect ratio |
| W E, R T, Y U, I O | Brightness, contrast, saturation, hue - / + |
| F1 F2 F3 F4 | About, open folder, open file, close file |
| F5 F6 F7 | Preferences, playlist, equalizer window |
| Ctrl+Alt+M, Ctrl+Shift+S, Ctrl+Alt+S | Slim mode, skin on/off, next skin |

PotPlayer's real defaults came from a third-party list, so a few keys may differ from your PotPlayer; fix them in `hotkeys.json`.

**Mouse:** click = pause, double-click = fullscreen, wheel = volume, right-click = menu, title-bar drag/double-click, edge drag to resize. Rebind in `mouse.json` with `gesture` names `click double middle right x1 x2 wheel_up wheel_down` (prefix `ctrl+`, `shift+`, `alt+` for the wheel).

**App name and icons:** save a `branding.json` in the config folder, e.g. `{ "schema": 1, "app_name": "My Player", "window_title_format": "{title} - {app_name}", "icons": { "app": "icons/app.svg" } }`. Icon paths are relative to that file. The internal `app_id` keeps your settings in place when you rename the app. Builds read the same file (override at build time with `branding.override.json`); `tools/make_icons.py master.svg` makes the PNG/ICO/ICNS set.

**Macros:** `{ "schema": 1, "macros": { "jump90": [ { "action": "seek", "args": [90] } ] } }` in `commands.json`, then bind `jump90` like any action. The `mpv` action runs raw mpv commands (`run`/`subprocess`/script commands are blocked).

## Skins
**Potluck VFD** is the built-in default skin: original artwork drawn by the app itself (nothing to download, nothing third-party), in the spirit of the dark, segmented-VFD skins this project is inspired by. It follows your **accent colour**, violet by default: **F5 > Appearance** (presets or any colour), or `"accent": "#8b5cf6"` in `branding.json`. **Default (Qt)** is a plain look with the project's own vector icons and the same accent. The playlist, equalizer, dialogs and menus follow whichever skin is active, and a playlist tab appears when the pointer reaches the right edge of the picture.

Real PotPlayer skins load too: put `.dsf` files in the **user skins folder** (`<config folder>/skins`) or in `./skins` next to the program, then right-click > **Skin**, press `Ctrl+Alt+S`, or start with `--skin NAME`; F5 > Skins can import one (**Add skin...**). Only BlackBoxVFD has been tested. Those skins keep their own colours (the accent setting applies to the built-in look).

**Credits and rights.** Potluck VFD is *inspired by* the BlackBoxVFD skins for Daum PotPlayer, whose author we could not reach: none of their artwork, files or layout data is used, every sprite is drawn from scratch by `potluck_player/defaultskin.py`. Third-party skin artwork belongs to its authors; it is loaded from your files and **never bundled** in releases (`skins/*.dsf` is git-ignored).

Optional, for your own copy of a third-party skin (new logo, splash and accent colour; not for redistribution without the author's permission):
```bash
pip install pillow pyside6-essentials
python tools/rebrand_skin.py ~/skins/SomeSkin.dsf --name Violet --accent "#8b5cf6"     # -> SomeSkin_Violet.dsf; see --help
```

### Other players' skins
Besides PotPlayer `.dsf` skins, the player loads compact skins of other players (drop the file in the skins folder and pick it from right-click > Skin):

| Format | Status |
|---|---|
| JetAudio `.jsk` | **Supported** (main window): background, buttons with hover and pressed states, seek and volume sliders, title and time. Checked against JetAudio's *Default Gunmetal Grey v3* |
| Winamp classic `.wsz` | Supported (main window): buttons, position and volume sliders, digit time, title. **Only tested with a skin generated for the test**, no real skin was available: reports welcome |
| VLC skins2 `.vlt` | Recognised, **not supported yet** (you get a message and keep your current skin) |

Notes: these skins are small audio-style windows; the main window hides while one is active (**Playlist** or the right-click menu brings it back; hotkeys keep working). Gadgets for features this player does not have are drawn but do nothing; there is no spectrum analyzer (the display area shows an idle dot grid). Two compact audio skins are built in (original artwork, inspired by JetAudio's layout, recoloured by the accent setting): **Potluck Audio** (display, seek bar, round transport buttons) and **Potluck Bar**, a slim JetAudio-style bar with prev/play/stop/next, a small display (title, time, time left), a seek line and volume. Skin artwork belongs to its authors and is loaded from your files, never bundled.

## Command line
```text
potluck [files...] [--skin NAME] [--renderer auto|gl|sw] [--config DIR] [--enqueue] [--fullscreen] [--slim]
               [--reload] [--print-config] [--list-actions]
               [--install] [--uninstall]                        # Linux AppImage: add/remove menu entry + default player
               [--register-defaults] [--unregister-defaults] [--self-test] [--version]
```
`--renderer auto` (default) uses libmpv's software renderer when OpenGL is only a software rasterizer (VMs, remote desktops) and the GPU otherwise. Force one with `--renderer gl|sw` or `POTLUCK_PLAYER_RENDER=gl|sw`.

## Testing and CI
```bash
pip install pytest PySide6-Essentials python-mpv
pytest tests/test_config.py tests/test_windows_registry.py                       # config, registry, packaging sync; no display
QT_QPA_PLATFORM=xcb LIBGL_ALWAYS_SOFTWARE=1 xvfb-run -a python tests/smoke_gui.py clip.mp4   # GUI smoke test (Linux)
xvfb-run -a tests/test_doubleclick.sh appimage      # install a built package and open a file like a file manager (appimage | tarball | deb)
```
`.github/workflows/build.yml` runs the unit tests, builds Linux (and runs the install tests), Windows (and runs `test-installer.ps1`), Nix and macOS, and on a `v*` tag publishes a release with `SHA256SUMS`.

## Status
Alpha.

| Target | State |
|---|---|
| Linux AppImage, .deb, .tar.gz | **Built and tested** on Ubuntu 24.04 with a virtual display: install, desktop-file validation, defaults registered for 34 media types, `gio open` starts the player with the file and shows a picture, a second open reuses the window, uninstall cleans up |
| NixOS flake and `shell.nix` | **Built and tested on NixOS** (nixpkgs-unstable, Python 3.14, PySide6 6.12.0, mpv 0.42.0): `./build-nixos.sh install` builds, passes the Qt/libmpv self-test and 14 unit tests, and registers 34 media types. Not yet checked: the declarative NixOS/home-manager modules and a real double-click |
| Windows setup.exe / .msi / zip | **Not run on Windows.** `build-windows.ps1` parses, the libmpv download was confirmed to contain `libmpv-2.dll`, the Inno/WiX generators produce valid output and the registry model is unit-tested. First Windows build: run `tests\test-installer.ps1` |
| macOS | script exists, never run |
| CI workflow | written, not yet run on GitHub |

Also not verified: Wayland move/resize, the GPU (OpenGL) renderer on real hardware (the software renderer is what was tested), other Linux distros and file managers. Not implemented: PotPlayer's other skin XMLs, text colour themes, file navigator (F12), DVD/TV/capture. Roadmap and requirement status: [PRD.md](PRD.md).

## Website
`docs/` is a static site (no build step) for GitHub Pages: `index.html`, one stylesheet, a little JavaScript for the accent picker, and real screenshots. Enable it in the repository settings (Pages, deploy from branch `main`, folder `/docs`); it is then served at `https://<user>.github.io/potluck-player/`. Details: [developer_tutorial.md](developer_tutorial.md#14-the-website-github-pages).

## Contributing
Read [AGENTS.md](AGENTS.md) (repo map), [developer_tutorial.md](developer_tutorial.md) (how things work and how to change them) and [SKILLS.md](SKILLS.md) (step-by-step recipes). Keep `PRD.md` and this README in sync with behavior changes.

## Author and license
**Prateek Raj Gautam** <prateekrajgautam@gmail.com>, author and maintainer.

Licensed under the **GNU General Public License v3.0 or later** (`GPL-3.0-or-later`, see [LICENSE](LICENSE)). Reasons and the list of third-party components: [BRANDING.md](BRANDING.md#3-license), [THIRD_PARTY.md](THIRD_PARTY.md). "PotPlayer", "Daum", "Kakao" and "KMPlayer" are trademarks of their owners and are used only to say what inspired this project. Skin artwork belongs to its authors.
