# PotLinux — Product Requirements Document

*Version 0.3 draft · 25 Oct 2026 · Owner: Yash · Status: Draft for review*

**Status legend used in every table:** **Done** = implemented and exercised in headless tests · **Partial** = exists but differs from the target · **Planned** = not built yet.

## 1. Summary

PotLinux is a cross-platform media player that behaves like Daum PotPlayer: PotPlayer's keyboard and mouse model, a skinnable window, and an "advanced control" bar. It is built on **PySide6 (Qt 6) + libmpv**, so it plays whatever mpv plays. Its first skin is **BlackBoxVFD\_PreMod3\_AdvCtrl**, loaded directly from the skin author's `.dsf` file.

This PRD fixes the product scope and, above all, makes the parts that will change **customizable without editing code**: hotkeys, mouse actions, the command (function) list, app name and icons, skins, file associations and packaging.

## 2. Goals and non-goals

**Goals**

1. PotPlayer-like feel on Linux first, then Windows, macOS and NixOS from one codebase.
2. Every hotkey, mouse action, name and icon is data (JSON + files), not code.
3. Switch skins at runtime like a normal player.
4. Register as the default app for media files on each OS.
5. One reproducible build per platform, driven by CI.

**Non-goals (for now)**

- Re-implementing PotPlayer's DirectShow filter graph, DVD/TV/camera capture, or its 3D modes.
- Bundling third-party skin artwork. Skins are loaded from the user's own files.
- A skin editor.

## 3. Users and use cases

| User | Need |
| --- | --- |
| PotPlayer switcher on Linux/NixOS | Same keys, same skin look, same muscle memory |
| Power user | Remap any key, mouse action or icon with a text file |
| Packager / distro maintainer | Clean builds, branding via config, standard MIME and desktop integration |
| Skin enthusiast | Drop a `.dsf` in a folder and switch to it |

## 4. Current state (v0.3)

| Area | State |
| --- | --- |
| Playback (mpv render API in a Qt OpenGL widget), playlist, drag-and-drop, resume position | **Done** (headless test; real-GPU picture check still pending) |
| `.dsf` skin loader: frameless window, title bar, borders, 71 px advanced bar, VFD sliders, bitmap digit font, codec/channel/file-type labels, 4 info pages | **Done** |
| Bar functions: A-B repeat, bookmarks, audio/sub sync, speed, frame step, D/S/B/T filters, EQ, normalizer, repeat modes, track menus, control panel | **Done** |
| Slim (JetAudio-slimbar-style) mode, fullscreen with floating bar | **Done** |
| Hotkeys and mouse mapping | **Partial** — defined in code tables (`KEYS`, `MOUSE`); not user-editable; several keys differ from PotPlayer (see 7.2) |
| Branding, icon customization, skin switcher, file associations, packaging | **Planned** |

Known unverified points: Wayland frameless move/resize, picture orientation/black-picture on some GPUs (env switches `POTLINUX_FLIP`, `POTLINUX_RGBA` exist), macOS and Windows runs.

## 5. Customization architecture

All customization follows one rule: **built-in defaults < system files < user files < command line / environment.** Later layers override earlier ones key by key.

| File | Purpose | Section |
| --- | --- | --- |
| `branding.json` | App name, window-title format, app icon and UI icon overrides, default skin | 10 |
| `hotkeys.json` | Key → command bindings | 7 |
| `mouse.json` | Mouse gesture → command bindings | 8 |
| `commands.json` (optional) | User-defined commands (macros, mpv property/script calls) | 9 |
| `skins/*.dsf` | Skin packages | 11 |
| `associations.json` | Which extensions/MIME types to register | 12 |

**User config directory (planned):**

```bash
# Linux / NixOS  : ${XDG_CONFIG_HOME:-~/.config}/potlinux/
# Windows        : %APPDATA%\PotLinux\
# macOS          : ~/Library/Application Support/PotLinux/
# Portable mode  : a file named portable.flag next to the executable
#                  makes the app use ./data/ instead (for USB / zip installs)
```

The settings identity (`app_id`, e.g. `org.example.potlinux`) is **separate from the display name**, so renaming the app never moves or loses a user's settings.

**Requirements**

| ID | Requirement | Status |
| --- | --- | --- |
| CFG-1 | Load and merge config layers in the order above | Planned |
| CFG-2 | Validate every JSON file against a versioned schema (`"schema": 1`); report errors with file and line, then continue with defaults | Planned |
| CFG-3 | Hot reload: a menu item and `--reload` re-read config without restarting | Planned |
| CFG-4 | `--print-config` dumps the effective merged config | Planned |
| CFG-5 | Unknown keys are preserved on save (forward compatibility) | Planned |

## 6. Functional requirements

### 6.1 Playback core

| ID | Requirement | Status |
| --- | --- | --- |
| PB-1 | Play any mpv-supported file or URL (yt-dlp for web URLs) | Done |
| PB-2 | Play/pause, stop, seek relative and absolute, click-to-seek slider | Done |
| PB-3 | Volume 0–130 %, mute, speed 0.1–8× (log slider 0.25–4×) | Done |
| PB-4 | Frame step forward/back, screenshot to `~/Pictures/PotLinux` | Done |
| PB-5 | Resume position per file; do not resume files that finished | Done |
| PB-6 | Audio and subtitle track menus, external subtitle loading, aspect-ratio override | Done |
| PB-7 | Subtitle visibility toggle, subtitle and audio delay | Done |
| PB-8 | Always-on-top, minimize/maximize/restore, fullscreen with idle-hide | Done (always-on-top not available on Wayland) |
| PB-9 | Mirror/flip, rotate, brightness/contrast/saturation/gamma/hue by key | Planned (control panel exists; keys do not) |

### 6.2 Playlist and navigation

| ID | Requirement | Status |
| --- | --- | --- |
| PL-1 | Playlist panel, add files/folders/URLs, double-click to play, drag-and-drop | Done |
| PL-2 | Repeat off/one/all, shuffle | Done |
| PL-3 | Bookmarks per file (add, previous, next, clear) saved in settings | Done |
| PL-4 | Bookmark list window (view and remove) | Planned |
| PL-5 | Save/load playlists (`.m3u8`) | Planned |
| PL-6 | File navigator panel (PotPlayer F12) | Planned |

### 6.3 Advanced control bar (skin-driven)

| ID | Requirement | Status |
| --- | --- | --- |
| BAR-1 | Layout, sprite coordinates, tooltips and command ids are read from the skin XML, not hard-coded | Done |
| BAR-2 | Four information pages: elapsed, remaining, video/audio bitrate, A-B times (click or key to cycle) | Done |
| BAR-3 | Right-click on a button runs the skin's alternate command (`AltCmdID`) | Done |
| BAR-4 | Command-id → action table is data (`commands.json` overrides) | Planned |
| BAR-5 | Honour skin text colour themes and the other skin XMLs (audio, mini, child, playlist) | Planned |

### 6.4 Single instance and command line

| ID | Requirement | Status |
| --- | --- | --- |
| CLI-1 | Opening a file while PotLinux runs sends it to the running instance (local socket) | Planned |
| CLI-2 | Flags: `--skin NAME`, `--config DIR`, `--fullscreen`, `--slim`, `--enqueue`, `--reload`, `--print-config`, `--register-defaults` | Planned |

## 7. Hotkeys

Bindings are **actions bound to keys**. The action list is in section 9; key bindings live in `hotkeys.json`.

### 7.1 Requirements

| ID | Requirement | Status |
| --- | --- | --- |
| HK-1 | Defaults ship as a built-in `hotkeys.json`; user file overrides per action | Planned |
| HK-2 | One action may have several keys; one key maps to one action per scope | Planned |
| HK-3 | Scopes: `app` (always), `player` (video focused), `fullscreen` | Planned |
| HK-4 | In-app keyboard editor (PotPlayer: F5 → General → Keyboard): double-click action, press key, conflict warning, reset-to-default, clear key | Planned |
| HK-5 | **PotPlayer parity pass**: align defaults with section 7.2 where the two differ | Planned |
| HK-6 | Optional global (system-wide) media keys via MPRIS (Linux), SMTC (Windows), MediaRemote (macOS) | Planned |

### 7.2 Default hotkeys and gap analysis

PotPlayer defaults below come from a third-party list (tutorialtactic.com, updated April 2026), **not** PotPlayer's official documentation, and that page contradicts itself on `Q`. Treat them as the working spec and verify against a PotPlayer install before HK-5 ships. "Today" is what PotLinux currently binds.

**Function keys**

| Action ID | PotPlayer | Today | Status |
| --- | --- | --- | --- |
| `about` | F1 | — | Planned |
| `open_folder` | F2 | menu only | Planned |
| `open_files` | F3 | F3, Ctrl+O | Done |
| `close_file` | F4 | — (Ctrl+Q quits) | Planned |
| `preferences` | F5 | — | Planned |
| `toggle_playlist` | F6 | F6 | Done |
| `equalizer` | F7 | F7 opens control panel | Partial — move control panel, bind F7 to EQ |
| `file_navigator` | F12 | — | Planned |

**Playback and navigation**

| Action ID | PotPlayer | Today | Status |
| --- | --- | --- | --- |
| `toggle_pause` | Space | Space | Done |
| `toggle_fullscreen` | Enter | Enter | Done |
| `leave_fullscreen` | Esc | Esc | Done |
| `seek` −5 s / +5 s | Left / Right | Left / Right | Done |
| `seek` ∓30 s | not in list | Ctrl+Left / Right | PotLinux extra |
| `volume` ±5 | Up / Down | Up / Down | Done |
| `toggle_mute` | not in list | M | PotLinux extra |
| `prev` / `next` file | Page Up / Page Down | PgUp / PgDn | Done |
| `seek_start` | Backspace | — | Planned |
| `goto` (time jump) | G | Ctrl+G | Partial |
| `speed` +/− | C / X | C / X | Done |
| `speed_reset` | Q (list also says Z elsewhere unspecified) | Z | Partial — bind both Q and Z |
| `frame_forward` / `frame_back` | F / D | F / D | Done |

**Subtitles, audio, screenshots**

| Action ID | PotPlayer | Today | Status |
| --- | --- | --- | --- |
| `sub_menu` | L | — | Planned |
| `sub_sync` ∓0.5 s / reset | `<` `>` / `/` | Alt+, Alt+. (±0.1 s) / Alt+/ | Partial |
| `audio_menu` | A | — | Planned |
| `audio_sync` ∓0.05 s | Shift+`<` / Shift+`>` | Ctrl+, / Ctrl+. (±0.1 s) | Partial |
| `toggle_normalize` | Shift+N | Ctrl+Shift+N | Partial |
| `screenshot` | Ctrl+E | Ctrl+E | Done |
| `screenshot_clipboard` / burst | Ctrl+C / Ctrl+G | — | Planned |

**Video image and filters**

| Action ID | PotPlayer | Today | Status |
| --- | --- | --- | --- |
| `mirror` / `flip_vertical` | Ctrl+Z / Ctrl+V | — | Planned |
| `aspect_cycle` | J | menu only | Planned |
| `brightness` −/+ 1 % | W / E | — | Planned |
| `contrast` −/+ | R / T | — | Planned |
| `saturation` −/+ | Y / U | — | Planned |
| `colour` −/+ | I / O | — | Planned |
| `filter` B (blur) | Ctrl+B | Alt+3 | Partial |
| `filter` D (3D denoise) | Ctrl+N | Alt+1 | Partial |
| `filter` T (temporal denoise) | Ctrl+M | Alt+4 (Ctrl+M is slim mode) | Partial — conflict |

**Bookmarks and A-B repeat**

| Action ID | PotPlayer | Today | Status |
| --- | --- | --- | --- |
| `bookmark_add` | P | Ctrl+B | Partial |
| `bookmark_list` | H | — | Planned |
| `ab_start` / `ab_end` | `[` / `]` | `[` / `]` | Done |
| `ab_toggle` | `\` (loop on/off) | `\` clears the points | Partial — change semantics |

**PotLinux-only defaults** (no PotPlayer equivalent; kept unless they collide with parity keys): `toggle_slim` Ctrl+M (to be moved when T-filter takes Ctrl+M), `toggle_on_top` Ctrl+T, `quit` Ctrl+Q, `open_url` Ctrl+U, `cycle_repeat` Ctrl+R, `toggle_subs` Alt+H, `cycle_page` Ctrl+Tab, `toggle_chrome` Ctrl+Shift+S, `toggle_eq` Ctrl+Shift+E.

### 7.3 `hotkeys.json` format

```json
{
  "schema": 1,
  "bindings": [
    { "action": "toggle_pause", "keys": ["Space"] },
    { "action": "seek", "args": [-5], "keys": ["Left"] },
    { "action": "seek", "args": [5],  "keys": ["Right"] },
    { "action": "speed_reset", "keys": ["Q", "Z"] },
    { "action": "filter", "args": ["B"], "keys": ["Ctrl+B"], "scope": "player" },
    { "action": "toggle_playlist", "keys": ["F6"] },
    { "action": "toggle_eq", "keys": [] }
  ]
}
```

Rules: key names follow Qt's `QKeySequence` text (`Ctrl+Shift+E`, `PgUp`, `F6`); an empty `keys` list **unbinds** an action; a binding with the same `action`+`args` as a default replaces it.

## 8. Mouse

| Gesture | Default action | PotPlayer-style | Status |
| --- | --- | --- | --- |
| Left click on video | `toggle_pause` | Yes | Done |
| Double-click video | `toggle_fullscreen` | Yes | Done |
| Wheel on video or bar | `volume` ±5 | Yes | Done |
| Right-click video or bar background | context menu | Yes | Done |
| Right-click a bar button | the skin's alternate command | Skin-defined | Done |
| Drag title bar | move window | Yes | Done |
| Double-click title bar | maximize/restore | Yes | Done |
| Drag window edge | resize | Yes | Done |
| Middle click, X1/X2 buttons, Ctrl+wheel | unbound by default | — | Planned |

`mouse.json` uses the same `action`/`args` shape as hotkeys, with `gesture` instead of `keys`: `click`, `double`, `middle`, `right`, `wheel_up`, `wheel_down`, `ctrl+wheel_up`, `x1`, `x2`.

## 9. Functions (command registry)

A **function** is a named action that keys, mouse gestures, skin buttons and menus can all call. The registry is the single list customization points at. Argument types are fixed so `hotkeys.json` can be validated.

| Group | Action IDs (args) | Status |
| --- | --- | --- |
| Transport | `toggle_pause`, `stop`, `prev`, `next`, `seek`(seconds), `seek_fraction`(0–1), `seek_start`, `goto` | Done except `seek_start` |
| Audio | `volume`(delta), `set_volume`(0–130), `toggle_mute`, `audio_sync`(delta or 0), `toggle_eq`, `toggle_normalize`, `audio_menu` | Done except `audio_menu` key |
| Speed | `speed`(delta), `set_speed`(value), `speed_reset` | Done |
| Video | `frame_forward`, `frame_back`, `screenshot`, `filter`(D/S/B/T), `control_box`, `aspect_cycle`, `mirror`, `flip_vertical`, `brightness`/`contrast`/`saturation`/`colour`(delta) | Partial |
| Subtitles | `toggle_subs`, `sub_sync`(delta or 0), `open_sub`, `sub_menu` | Partial |
| Loop and marks | `ab_start`, `ab_end`, `ab_reset`, `ab_toggle`, `bookmark_add`, `bookmark_next`, `bookmark_prev`, `bookmark_clear`, `bookmark_list`, `cycle_repeat`, `shuffle_toggle` | Partial |
| Files and playlist | `open_files`, `open_folder`, `open_url`, `close_file`, `toggle_playlist`, `playlist_save`, `playlist_load`, `file_navigator` | Partial |
| Window | `toggle_fullscreen`, `leave_fullscreen`, `toggle_slim`, `toggle_chrome`, `toggle_on_top`, `minimize`, `maximize`, `restore`, `cycle_page`, `quit` | Done |
| App | `preferences`, `about`, `skin_next`, `skin_set`(name), `reload_config`, `register_defaults` | Planned |
| Power | `mpv`(command…) — run any mpv command or property change from JSON | Planned |

**FN-1** Every action has a stable ID, a one-line description and an argument schema, exposed by `--list-actions`. **FN-2** `commands.json` can define macros, for example `"jump_90": [{"action":"seek","args":[90]}]`, usable anywhere an action is. **FN-3** The skin command-id table (`ID_PLAY_SPEED_FASTER` → action) moves out of code into data.

## 10. Branding: name and icons from JSON

| ID | Requirement | Status |
| --- | --- | --- |
| BR-1 | Display name, window-title format and about text come from `branding.json` | Planned |
| BR-2 | App icon from a file (SVG preferred; PNG 16–512; ICO and ICNS accepted) | Planned |
| BR-3 | Optional overrides for UI icons used by the plain (non-skin) Qt controls: play, pause, stop, prev, next, open, mute, volume, fullscreen, playlist, slim | Planned |
| BR-4 | Icon lookup order: path in JSON → user icon directory → theme icon (Linux) → built-in | Planned |
| BR-5 | Missing or unreadable files fall back silently to built-ins and log a warning | Planned |
| BR-6 | Build tooling reads the same file, so the installer, `.desktop` entry, `.app` name and Windows shortcut carry the custom name and icon | Planned |
| BR-7 | `tools/make_icons.py` turns one master SVG/PNG into the ICO, ICNS and PNG set | Planned |

```json
{
  "schema": 1,
  "app_id": "org.example.potlinux",
  "app_name": "PotLinux",
  "window_title_format": "{title} - {app_name}",
  "default_skin": "BlackBoxVFD_PreMod3_AdvCtrl",
  "icons": {
    "app": "icons/app.svg",
    "ui": {
      "play": "icons/play.svg",
      "pause": "icons/pause.svg",
      "stop": "icons/stop.svg"
    },
    "mime": "icons/media-file.svg"
  }
}
```

Paths are relative to the file that contains them. `app_id` is read once and must stay stable.

## 11. Skins — load different skins like a normal player

| ID | Requirement | Status |
| --- | --- | --- |
| SK-1 | Skin search paths: bundled `skins/`, user `skins/`, `--skin FILE` | Partial (bundled, user dir and env var work) |
| SK-2 | Skin menu in the context menu and Preferences: list all found skins plus **Default (Qt)**, apply immediately, remember the choice | Planned |
| SK-3 | Switch skins at runtime without restarting or interrupting playback | Planned |
| SK-4 | Import: **Add skin…** copies a `.dsf` into the user skin directory after validation | Planned |
| SK-5 | `skin_next` / `skin_set` actions so a key can cycle skins | Planned |
| SK-6 | Validation: must contain `Main.png` and `VideoSkin.xml`; size limits; parse errors fall back to the default skin with a message | Partial (falls back on error, no message UI) |
| SK-7 | Skin metadata (name, author, version) shown in the menu | Planned |
| SK-8 | Per-skin hotkey overrides (optional) | Planned |
| SK-9 | Skin packages other than PotPlayer `.dsf` (later) | Planned |

The skin loader is data-driven (it reads positions and commands from the skin XML), so a different PotPlayer skin should load without code changes, though only the one skin has been tested.

## 12. Register as the default app for media files

| ID | Requirement | Status |
| --- | --- | --- |
| FA-1 | Ship a list of video and audio extensions/MIME types in `associations.json`; user can enable or disable groups | Planned |
| FA-2 | **File associations** dialog in Preferences plus `--register-defaults` / `--unregister-defaults` | Planned |
| FA-3 | Registration is per user, no admin rights required | Planned |
| FA-4 | "Open with" and double-click from the file manager open in the running instance (CLI-1) | Planned |

| OS | Mechanism | Limit to document in the UI |
| --- | --- | --- |
| Linux | Install `potlinux.desktop` with `MimeType=` list and `Exec=… %F`; run `update-desktop-database`; set defaults with `xdg-mime default potlinux.desktop <mime>` | Desktop environments may keep their own default until the user confirms |
| NixOS | Declarative: `xdg.mimeApps.defaultApplications` (home-manager) or `xdg.mime.defaultApplications` (NixOS module) | Done through the flake module, not at runtime |
| Windows | Per-user registry: ProgID under `HKCU\Software\Classes`, `Capabilities` plus `RegisteredApplications` so the app appears in **Settings → Default apps** | Windows 10/11 do not allow silent default changes; the app opens `ms-settings:defaultapps` for the user to confirm |
| macOS | `CFBundleDocumentTypes` and UTIs in `Info.plist`; the user sets the default via Finder → Get Info → Open with → Change All (or a helper such as `duti`) | No supported silent default change |

```bash
# Linux example (commented, runnable once the .desktop file is installed)
# 1. install the launcher entry for the current user
install -Dm644 potlinux.desktop ~/.local/share/applications/potlinux.desktop
# 2. refresh the desktop database
update-desktop-database ~/.local/share/applications
# 3. make it the default for common media types
for m in video/mp4 video/x-matroska video/webm video/x-msvideo video/quicktime \
         audio/mpeg audio/flac audio/ogg audio/x-wav audio/mp4; do
  xdg-mime default potlinux.desktop "$m"
done
```

Default extension groups: **Video** mp4, mkv, webm, avi, mov, m4v, ts, mpg/mpeg, wmv, flv · **Audio** mp3, flac, ogg, opus, wav, m4a, aac, wma, ape · **Playlists** m3u, m3u8 · **Discs** iso (off by default).

## 13. Build and distribution

Target: one tagged release produces an artifact for every platform from CI. **Everything in this section is proposed and has not been run yet**; the first milestone is to build and smoke-test each target.

| ID | Requirement | Status |
| --- | --- | --- |
| PKG-1 | Single version string (`pyproject.toml`) shared by all targets | Planned |
| PKG-2 | Linux: AppImage (portable) and Flatpak; `.deb` optional | Planned |
| PKG-3 | Windows: installer (Inno Setup) and portable zip, both with `libmpv-2.dll` bundled | Planned |
| PKG-4 | macOS: universal or per-arch `.app` in a `.dmg`, signed and notarized | Planned |
| PKG-5 | NixOS/Nix: flake with package, dev shell, overlay, NixOS module and home-manager module | Planned |
| PKG-6 | CI matrix on tags builds all targets, publishes checksums, and runs a headless smoke test (launch, play a 2-second clip, exit 0) | Planned |
| PKG-7 | Branding (name, icon) applied from `branding.json` at build time | Planned |
| PKG-8 | Skin artwork is never bundled in public releases | Planned |

**Common prerequisites**

```bash
# Python 3.11+, then:
python -m venv .venv && . .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install PySide6-Essentials python-mpv pyinstaller
# libmpv must be present on the build machine (see per-OS notes below)
```

**Linux — AppImage**

```bash
# build a onedir bundle with PyInstaller (libmpv shipped inside)
pyinstaller --noconfirm --windowed --name potlinux \
  --add-data "skins:skins" --add-data "branding:branding" \
  --add-binary "$(ldconfig -p | awk '/libmpv.so.2/{print $NF; exit}'):." \
  potlinux.py
# wrap dist/potlinux into an AppDir (AppRun, .desktop, icon) and pack it
appimagetool PotLinux.AppDir PotLinux-x86_64.AppImage
```

Flatpak is the preferred route for GPU/Wayland compatibility: manifest on `org.kde.Platform` (Qt 6) with an `mpv` module, `--socket=wayland --socket=fallback-x11 --device=dri --filesystem=xdg-videos:ro`.

**Windows — installer and portable zip**

```bash
# libmpv-2.dll comes from a libmpv build (not shipped by mpv.io); place it next to the exe
pyinstaller --noconfirm --windowed --name potlinux \
  --add-data "skins;skins" --add-data "branding;branding" \
  --add-binary "libmpv-2.dll;." --icon icons/app.ico potlinux.py
# installer: Inno Setup script reads AppName/AppVersion from branding.json at build time
iscc packaging\windows\potlinux.iss
# portable: zip dist\potlinux and add an empty portable.flag
```

**macOS — .app and .dmg**

```bash
brew install mpv create-dmg dylibbundler       # provides libmpv.2.dylib
pyinstaller --noconfirm --windowed --name PotLinux \
  --osx-bundle-identifier org.example.potlinux --icon icons/app.icns potlinux.py
dylibbundler -od -b -x dist/PotLinux.app/Contents/MacOS/potlinux \
  -d dist/PotLinux.app/Contents/Frameworks -p @executable_path/../Frameworks
codesign --deep --force --options runtime --sign "Developer ID Application: …" dist/PotLinux.app
xcrun notarytool submit PotLinux.zip --keychain-profile AC_NOTARY --wait
create-dmg PotLinux.dmg dist/PotLinux.app
```

Build arm64 and x86\_64 on matching runners (or a universal build if all dependencies are universal).

**NixOS / Nix — flake**

```nix
# flake.nix (skeleton; the current shell.nix already provides the dev environment)
{
  inputs.nixpkgs.url = "github:NixOS/nixpkgs/nixos-unstable";
  outputs = { self, nixpkgs }: let
    forAll = nixpkgs.lib.genAttrs [ "x86_64-linux" "aarch64-linux" ];
  in {
    packages = forAll (system: let pkgs = nixpkgs.legacyPackages.${system}; in {
      default = pkgs.python3Packages.buildPythonApplication {
        pname = "potlinux"; version = "0.3"; pyproject = true;
        src = ./.;
        build-system = [ pkgs.python3Packages.setuptools ];
        dependencies = with pkgs.python3Packages; [ pyside6 mpv ];
        nativeBuildInputs = [ pkgs.qt6.wrapQtAppsHook ];
        buildInputs = [ pkgs.qt6.qtwayland pkgs.mpv-unwrapped ];
        dontWrapQtApps = false;
        postInstall = ''
          install -Dm644 potlinux.desktop $out/share/applications/potlinux.desktop
        '';
      };
    });
    nixosModules.default = { config, lib, pkgs, ... }: {
      options.programs.potlinux.enable = lib.mkEnableOption "PotLinux";
      config = lib.mkIf config.programs.potlinux.enable {
        environment.systemPackages = [ self.packages.${pkgs.system}.default ];
        xdg.mime.defaultApplications = { "video/mp4" = "potlinux.desktop"; };
      };
    };
  };
}
```

```bash
nix build .#default          # build
nix run .#default -- file.mkv
# NixOS config:  imports = [ potlinux.nixosModules.default ];  programs.potlinux.enable = true;
```

**CI (GitHub Actions) matrix, proposed**

```yaml
# .github/workflows/release.yml (outline)
on: { push: { tags: ["v*"] } }
jobs:
  build:
    strategy:
      matrix:
        include:
          - { os: ubuntu-22.04, target: linux-appimage }
          - { os: windows-latest, target: windows }
          - { os: macos-14, target: macos-arm64 }
          - { os: macos-13, target: macos-x86_64 }
    runs-on: ${{ matrix.os }}
    steps:
      - uses: actions/checkout@v4
      - run: ./packaging/${{ matrix.target }}/build.sh      # builds, then smoke-tests headless
      - uses: actions/upload-artifact@v4
  nix:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: DeterminateSystems/nix-installer-action@main
      - run: nix build .#default && nix flake check
```

## 14. Non-functional requirements

| Area | Requirement |
| --- | --- |
| Performance | UI stays responsive during file open (no blocking mpv calls on the UI thread); 1080p30 playback with hardware decoding where available |
| Security | Skins are read from zip in memory with size caps; JSON is schema-validated; no code execution from config (the `mpv` action runs only mpv commands) |
| Accessibility | Every action reachable by keyboard; tooltips on all bar buttons; high-contrast fallback skin (Default Qt) |
| Compatibility | Linux X11 and Wayland, Windows 10/11, macOS 12+, NixOS stable and unstable |
| Licensing | **Needs a decision.** libmpv builds are usually GPL; PySide6 is LGPL. Bundling libmpv in binaries means the combined distribution must satisfy the GPL, so pick the project license and ship source offers and notices accordingly. Skin artwork remains the skin author's property |
| Privacy | No telemetry; config stays local |

## 15. Milestones

| Milestone | Scope | Exit criterion |
| --- | --- | --- |
| M1 — Config core | CFG-1..5, `hotkeys.json`, `mouse.json`, action registry with `--list-actions` | A key remapped in JSON takes effect after `--reload` |
| M2 — PotPlayer parity | HK-5, function keys F1–F12, image/audio/subtitle keys, bookmark list, A-B toggle | Section 7.2 has no **Partial** rows except deliberate PotLinux extras |
| M3 — Branding and skins | BR-1..7, SK-2..7 | Rename the app and swap an icon through JSON only; switch skins live |
| M4 — Integration | CLI-1/2, FA-1..4 on Linux | Double-click an `.mkv` in the file manager plays in the running instance |
| M5 — Packaging | PKG-1..8 for Linux, Windows, macOS, Nix | Tagged release publishes all artifacts and every smoke test passes |
| M6 — Hardening | Real-GPU and Wayland verification, license decision, docs | Open risks below closed |

## 16. Risks and open questions

| Risk / question | Impact | Mitigation / owner |
| --- | --- | --- |
| PotPlayer defaults came from a third-party page that contradicts itself (`Q`) | Wrong parity keys | Verify on a real PotPlayer install before M2 |
| macOS OpenGL is deprecated; Qt's GL widget plus mpv render API may glitch | macOS target slips | Test early on both architectures; fall back to mpv's Metal/`libmpv` software path |
| Windows blocks silent default-app changes | Registration is semi-manual | Document it; open the Default apps page |
| Picture black/flipped on some GPUs (seen in software GL) | Broken video | Keep env switches; add a startup self-test |
| Frameless move/resize on Wayland not verified | Window feels broken | Test on GNOME and KDE; keep native-frame option |
| libmpv licensing | Distribution obligations | Decide license (open question 1) |
| Skin artwork rights | Cannot ship skins | Load from user files only |
| Open question 1 | Project license (GPL vs LGPL build of libmpv)? | Owner |
| Open question 2 | Support non-PotPlayer skin formats (VLC skins2) in M3 or later? | Owner |
| Open question 3 | Keep PotLinux extras that collide with parity keys, or move them? | Owner |

## 17. Acceptance criteria

1. Editing `hotkeys.json` (rebind `Space`, unbind `F7`) and running `--reload` changes behavior with no code edit; a conflicting binding prints a clear warning.
2. Changing `app_name` and `icons.app` in `branding.json` changes the window title, About box, taskbar/dock icon and generated launcher/installer names, while saved settings are untouched.
3. The skin menu lists every skin in the bundled and user folders plus Default (Qt); choosing one restyles the window in under a second while playback continues; a broken skin falls back with a visible message.
4. After `--register-defaults` (Linux) double-clicking an `.mkv`, `.mp3` and `.flac` opens PotLinux; on Windows and macOS the app guides the user to the OS confirmation step.
5. Every function key in section 7.2 either performs its PotPlayer action or is listed as a deliberate deviation.
6. A tagged release produces a Linux AppImage, Windows installer and zip, macOS dmg, and a Nix build, each of which launches, plays a 2-second clip and exits cleanly in CI.

## Appendix A — Associations file

```json
{
  "schema": 1,
  "groups": {
    "video":     { "enabled": true,  "ext": ["mp4","mkv","webm","avi","mov","m4v","ts","mpg","mpeg","wmv","flv"] },
    "audio":     { "enabled": true,  "ext": ["mp3","flac","ogg","opus","wav","m4a","aac","wma","ape"] },
    "playlists": { "enabled": true,  "ext": ["m3u","m3u8"] },
    "discs":     { "enabled": false, "ext": ["iso"] }
  }
}
```

## Appendix B — Mouse file

```json
{
  "schema": 1,
  "bindings": [
    { "gesture": "click",      "action": "toggle_pause" },
    { "gesture": "double",     "action": "toggle_fullscreen" },
    { "gesture": "wheel_up",   "action": "volume", "args": [5] },
    { "gesture": "wheel_down", "action": "volume", "args": [-5] },
    { "gesture": "middle",     "action": "toggle_mute" },
    { "gesture": "x1",         "action": "prev" },
    { "gesture": "x2",         "action": "next" }
  ]
}
```
