# Potluck Player — Product Requirements Document (PRD)

*Version 0.9 · 2 Dec 2026 · Owner: Yash · Codebase: v0.4.0 · Supersedes PRD.md v0.5, v0.4 and `PRD V0.1.md` (v0.3 draft)*

**Status legend:** **Done** = implemented and covered by a test or run · **Done (code read)** = present in code, not exercised by a test or GUI run · **Partial** = exists but differs from the target · **Planned** = not built yet.
**How this version was checked:** the v0.4.0 source was read against the previous PRD; 14 pytest tests pass (13 without PySide6). In this revision the Linux packages were **built from scratch and tested on Ubuntu 24.04** (AppImage, .deb, tar.gz: install, desktop-file validation, 34 MIME defaults, `gio open`, single instance, uninstall). Nix files were syntax-parsed and their nixpkgs attributes checked, the Windows script was parse-checked and its libmpv download confirmed, but **no Nix build, Windows run, GPU, Wayland or macOS run was done**. Platform build instructions: `README.md` and `developer_tutorial.md`.

### Changelog
**0.9.5 (13 Dec 2026)** Real addresses applied everywhere (repo `github.com/mgeekin/potluckplayer.mgeek.in`, site `potluckplayer.mgeek.in`, `docs/CNAME`). **Download links after every build**: CI job `publish` releases the files (`nightly` pre-release for main, a normal release for `v*` tags), `tools/update_artifacts.py` writes `docs/artifacts.json` and the README table, the website shows them as buttons and falls back to the release page. CI test fix: Qt-dependent tests skip when system libraries (libEGL) are missing and the runner now installs them. 27 tests.

**0.9.4 (11 Dec 2026)** Built-in **Potluck Bar** (560x58 slim JetAudio-style bar skin) next to Potluck Audio; both share `potluckaudio._Kit`. Fixed another handler that assumed the plain controls (`b_play`). Not yet rebuilt into the Linux/Nix/Windows packages.

**0.9.3 (10 Dec 2026)** Other skin formats: `skinformats/` package with a format-neutral `AudioSkin` model and `AudioSkinWindow`. **JetAudio `.jsk` loader** (OLE2 + bitmap bundle + script, verified on Default_Gray_v3.jsk), **Winamp `.wsz` loader** (tested with a generated skin only), VLC `.vlt` recognised but unsupported, and the original built-in audio skin **Potluck Audio** (accent-aware). Audio skins replace the main window while active; hotkeys follow the visible window. New dependency: `olefile`. 23 tests.

**0.9.2 (9 Dec 2026)** Settings and hotkeys taken from the user's PotPlayer configuration: `defaults/settings.json` (window 1059x642 and remembered position, volume 55, resume and history, `hwdec=auto-safe`, always-on-top off, control box 300x159, update check off), extension lists for audio (22), video (+3gp, m2ts, rmvb, vob, ogv), playlists (cue, dpl, m3u, m3u8, mpl, pls, xspf, wax) and a new subtitles group; playlist parsers (`playlists.py`), subtitle files open as subtitles; `Z` toggles 1x, `Delete` / `Shift+Delete` trash or delete the last played file; "Add to playlist" shell integration (Linux desktop action, Windows `shell\enqueue` verb). The JetAudio `.jsk` format was decoded (`tools/inspect_jsk.py`); loaders for JetAudio, Winamp and VLC skins and an audio skin are NOT built yet (see HANDOFF.md).

**0.9.1 (8 Dec 2026)**
- **Build fixes found by running the builds on other machines.** Linux container build failed in PyInstaller (`libpython3.10.so.1.0` not found): the container now installs `libpython3.X` and `build-linux.sh` checks for it first. Windows build failed unpacking libmpv (the archive uses the BCJ2 filter, which `py7zr` cannot read; I had only listed its contents earlier, not extracted it): replaced by tar.exe, then 7-Zip, then the standalone 7zr.exe. Verified here by extracting the real archive with bsdtar and 7-Zip and by running the PowerShell function through both branches; the 7zr.exe download branch is not testable here.
- **Website** in `docs/` for GitHub Pages: accent picker with real screenshots, features, install blocks, credits. Checked in Chromium at desktop and phone widths (no console errors, no horizontal scroll, picker works with mouse and keyboard).

**0.9 (2 Dec 2026)**
- Renamed to **Potluck Player**. The command you type is now simply **`potluck`** (Python package `potluck_player`, deb/Nix package `potluck-player`, repository `potluck-player`; `nix run .#potluck`, `programs.potluck`).
- `build-nixos.sh`: plain run installs nothing and says what to do next; new `install` (replaces an older install, also the old like_potplayer), `uninstall` (unregisters defaults, removes the profile entry) and `status`; the dev shell has a `potluck` command. Config folder is now `~/.config/potluck_player/`; run the old build's `--unregister-defaults` first.
- **Violet accent** everywhere (logo, default theme, built-in skin), user-selectable: Preferences > Appearance (presets, custom colour, reset) or `branding.json` `"accent"`.
- **Original built-in skin "Potluck VFD"** (`defaultskin.py`): every sprite drawn in code, own layout, accent as a parameter, credited as *inspired by* the BlackBoxVFD skins. It is the default skin; the third-party re-brand tool stays for personal use only.
- Tests: built-in skin satisfies the loader and follows the accent; plain-look accent theme.

**0.8 (1 Dec 2026)** License decided: GPL-3.0-or-later (`LICENSE`, SPDX headers, metadata, Nix, nixpkgs draft); author and maintainer Prateek Raj Gautam; new logo and vector icon set (`icons.py`); `tools/rebrand_skin.py`; `BRANDING.md`, `THIRD_PARTY.md`; About box shows author and license.

**0.7 (30 Nov 2026)** `Q` = `image_reset`, `Z` = `speed_reset`, `F7` = 10-band Equalizer window; skin-derived theme for all Qt popups; hover-revealed playlist tab on the picture's right edge; nixpkgs draft and guide.

**0.6 (29 Nov 2026)** Build, install and file-association work: Linux packages tested, Nix flake/shell fixed and built on NixOS, Windows scripts hardened, CI workflow added, generated `.desktop` kept in sync by a test.

## 1. Summary
Potluck Player (command `potluck`; "PotLinux" and `like_potplayer` in older docs) is a cross-platform media player that behaves like Daum PotPlayer: PotPlayer's keyboard and mouse model, a skinnable frameless window, and the "advanced control" bar. It is built on **PySide6 (Qt 6) + libmpv**, so it plays whatever mpv plays (web URLs through yt-dlp). Its target skin is **BlackBoxVFD_PreMod3_AdvCtrl**, loaded from the user's own `.dsf` file. Hotkeys, mouse, names, icons, associations and macros are data (JSON), not code.

## 2. Goals and non-goals
**Goals**
1. PotPlayer-like feel on Linux first, then Windows, macOS and NixOS from one codebase.
2. Every hotkey, mouse action, name and icon is data (JSON + files).
3. Switch skins at runtime.
4. Register as the default app for media files on each OS.
5. One reproducible build per platform, driven by CI.

**Non-goals:** PotPlayer's DirectShow filter graph, DVD/TV/capture, 3D modes; bundling third-party skin artwork; a skin editor.

## 3. Current state (v0.4.0)
| Area | State | Basis |
| --- | --- | --- |
| Playback, playlist, drag-and-drop, resume | **Done** | README: run headless with software renderer; GPU renderer unverified on real hardware |
| `.dsf` skin loader, advanced bar, VFD sliders, bitmap digits, info pages | **Done** | README + code |
| Bar functions (A-B, bookmarks, sync, speed, frame step, filters, EQ, track menus) | **Done** | code |
| Slim mode, fullscreen with floating bottom bar | **Done** | code |
| Layered JSON config, `--print-config`, `--reload`, `--list-actions`, errors reported | **Done** | pytest + code |
| Hotkeys, mouse, branding, macros from JSON; in-app keyboard editor | **Done** | pytest + code |
| Skin switching live (menu, `Ctrl+Alt+S`, `--skin`), Add skin | **Done (code read)** | code |
| Single instance (local socket), CLI flags | **Done (code read)**; README says run on Ubuntu | README |
| File associations: Linux | **Done** | tested end to end for all three packages (this revision) |
| File associations: Windows | **Partial** | registry model unit-tested; installer registry/WiX output generated and validated; never run on Windows |
| File associations: NixOS | **Partial** | flake modules (`defaultForMedia` -> `xdg.mime` / `xdg.mimeApps`) and installed `.desktop` written; not built |
| Packaging: Linux AppImage / deb / tar.gz | **Done** | rebuilt and install-tested in this revision |
| Packaging: Windows, Nix | **Partial** | scripts fixed and statically checked; not run |
| Packaging: macOS | **Partial** | script exists; never run |
| CI workflow | **Partial** | `.github/workflows/build.yml` added (tests, Linux, Windows, Nix, macOS, release); not yet run on GitHub |
| Documentation | **Done** | `README.md` (GitHub, per-platform build), `developer_tutorial.md`, `AGENTS.md`, `SKILLS.md`, this PRD |

### 3.1 Feedback items (previous PRD 3.1) — reassessed
| # | Item | Status now | What is left |
| --- | --- | --- | --- |
| 3.1.1 | `Q` resets brightness/contrast/hue; `Z` resets speed | **Done** (0.7; test `test_potplayer_picture_and_speed_reset_keys`) | `image_reset` action and `a_image_reset` already exist. `hotkeys.json` still binds `speed_reset` to `["Q","Z"]` and nothing to `image_reset`. Change JSON, add a test, update README |
| 3.1.2 | Fullscreen: moving to the top reveals title bar buttons | **Planned** | `on_mouse_move` only handles the bottom 15 %. `enter_fs` hides `self.chrome`; the title bar must be reparented into the view like the bottom bar |
| 3.1.3 | Richer Preferences (F5) | **Partial** | 3 tabs exist: Keyboard, Skins (apply, add), Files and config. Missing: Playback, Advanced, per-extension checkboxes, skin preview, grouped key list |
| 3.1.4 | Way back after hiding the skin | **Done (code read)** | `Ctrl+Shift+S` is an application-wide shortcut and the video's right-click menu stays active. Add a "Skin on/off" item to the context menu; keep chrome hidden state across fullscreen (`leave_fs` re-shows everything) |
| 3.1.5 | Keep PRD and README current | **Partial** | This revision fixes the PRD; README still lists `Q (or Z)` and claims a CI workflow |

### 3.1b Feedback of 30 Nov 2026 (0.7)
| # | Item | Status | Notes |
| --- | --- | --- | --- |
| 3.1b.1 | Some hotkeys differ from PotPlayer; `Q` must reset picture | **Partial** | `Q` fixed; `F7` now opens an Equalizer window (`toggle_eq` keeps the bar button, no default key); `Z` = speed reset. Full parity still needs a check against a real PotPlayer install (the reference list is third-party) |
| 3.1b.2 | Playlist, equalizer and other popups ignore the skin | **Done (offscreen screenshots)** | `Skin.theme()` samples background, text and accent from the skin art; `make_qss` styles every widget, dialog, menu, scrollbar and tooltip. Verified visually with BlackBoxVFD (black, cyan VFD text, blue accent). Not yet checked with a second skin or on a real display |
| 3.1b.3 | Playlist toggle tab on the right border, revealed on hover (as in PotPlayer/KMPlayer) | **Done (offscreen screenshots)** | `PlaylistTab` uses the skin's own open/close sprites (states normal/hover/pressed); plain tab without a skin. Hover reveal verified by synthetic hover only |
| 3.1b.4 | Skin art for the playlist window itself (PlayList.png, ScrollBar.bmp, Control.png) | **Planned** | The list is themed by colour, not drawn from the skin's PlayList sprites |
| 3.1b.5 | Share the package with other NixOS users | **Partial** | Draft `packaging/nixpkgs/package.nix` + `maintainers-entry.nix`; license now chosen. Still needed: tag a release, source hash, your numeric GitHub id, final name. Users can already install from the GitHub flake |

### 3.1c Branding request of 1 Dec 2026 (0.8)
| # | Item | Status | Notes |
| --- | --- | --- | --- |
| 3.1c.1 | New icon theme | **Done (offscreen screenshots)** | amber logo, vector icon set for the plain skin, amber default theme |
| 3.1c.2 | Re-brand the attached skin (logo, branding) so it can be the default skin | **Partial** | `tools/rebrand_skin.py` works (screenshot-verified). It is a derivative of the skin author's artwork: it cannot be bundled in releases without that author's permission (OQ-6), so the repo ships the tool and a silent fallback, not the `.dsf` |
| 3.1c.3 | Unique name and tagline, open-source story | **Done (proposal)** | `BRANDING.md`: 5 options, recommendation Potluck Player, README story; rename not yet applied (OQ-5) |
| 3.1c.4 | Open-source license suitable for nixpkgs; author and maintainer | **Done** | GPL-3.0-or-later; Prateek Raj Gautam <prateekrajgautam@gmail.com> in `pyproject.toml`, branding, About, SPDX headers, nixpkgs draft |

### 3.1d Request of 2 Dec 2026 (0.9)
| # | Item | Status | Notes |
| --- | --- | --- | --- |
| 3.1d.1 | Name: Potluck Player | **Done** | rename applied across code, packaging, Nix, CI, docs; Linux packages rebuilt under the new name |
| 3.1d.2 | Violet accent | **Done (offscreen screenshots)** | logo, `DEFAULT_THEME`, built-in skin, playlist, dialogs |
| 3.1d.3 | A default skin that is legally ours, similar in spirit to the skin the project is built around | **Done (first version)** | Potluck VFD. "Subtle changes" to the third-party artwork would still be a derivative work, so the skin is original instead. It is simpler than BlackBoxVFD (no info pages, no animated labels); polishing it is open work |
| 3.1d.4 | Option to change the accent of the default theme | **Done** | applies live to Potluck VFD and to Default (Qt); other `.dsf` skins keep their colours (an optional hue-remap for them is Planned) |

### 3.2 New findings
| # | Finding | Impact | Action |
| --- | --- | --- | --- |
| F-1 | Context menu and slim-button tooltip said slim mode is `Ctrl+M` (it is `Ctrl+Alt+M`) | Wrong UI hints | **Closed in 0.7** |
| F-2 | `.github/workflows/release.yml` was documented but absent | PKG-6 unmet | **Closed:** `build.yml` added; first GitHub run still pending |
| F-8 | `shell.nix` `shellHook` started the app on every `nix-shell`/`nix develop --command` | Dev shell unusable non-interactively | **Fixed** |
| F-10 | First real NixOS build failed: `pythonRuntimeDepsCheck` (pip dependency names differ from nixpkgs); dev shell printed `Cannot load libcuda.so.1` | Package did not build | **Closed**: `dontCheckRuntimeDeps`, `/run/opengl-driver/lib` on `LD_LIBRARY_PATH`; rebuild confirmed on NixOS |
| F-9 | Flake copied `dist/`, `build/`, venvs and `.dsf` skin artwork into `/nix/store` (`path:` source) | Huge store paths, artwork rights | **Fixed** (source filter) |
| F-10 | Nix `.desktop` listed 17 MIME types vs 34 registered by the app | Inconsistent double-click coverage | **Fixed**: generated by `tools/gen_desktop.py`, a test keeps it in sync |
| F-11 | `pip install .` warned about `defaults`/`assets` packages; Windows libmpv `.7z` needed a `tar.exe` with LZMA support | Noisy/fragile builds | **Fixed** (`pyproject.toml`; `py7zr` extraction) |
| F-3 | `mouse.json` ships 4 bindings; middle, X1, X2, Ctrl+wheel are supported but unbound | Fewer PotPlayer-like gestures | Add defaults, e.g. middle = `toggle_mute`, X1/X2 = `prev`/`next` |
| F-4 | `file_navigator` (F12) not in the action registry | Gap vs PotPlayer | Keep Planned |
| F-5 | `AGENTS.md` named `MpvWidget`; the classes are `MpvGLWidget` / `MpvSoftWidget` in `video.py` | Agents search the wrong symbol | Fixed in AGENTS.md |
| F-6 | `PRD V0.1.md` sits in the repo with a space in its name and stale status | Two PRDs disagree | Archive or delete it |
| F-8 | `shell.nix` ran the app in `shellHook`; flake copied build output and skin artwork into the store | Broken dev shell, huge store paths, artwork leak | **Closed in 0.6** |
| F-9 | Packaged `.desktop` listed 17 MIME types while `--register-defaults` writes 34 | Nix users miss `.avi`, `.opus`, `.m3u8`... | **Closed in 0.6** (generated + test) |
| F-7 | Hotkey `scope` (app / player / fullscreen) from the old PRD is not implemented: every binding is an `ApplicationShortcut` | Keys such as `Q` fire in dialogs? (unverified) | Decide: implement scopes or drop HK-3 |

## 4. Customization architecture
One rule: **built-in defaults < user files < `--config DIR` / `$POTLUCK_PLAYER_CONFIG`.** Later layers override earlier ones key by key.

| File | Purpose |
| --- | --- |
| `hotkeys.json` | key -> action bindings |
| `mouse.json` | mouse gesture -> action bindings |
| `branding.json` | app name, title format, icons, default skin, `app_id` |
| `associations.json` | extension groups to register |
| `commands.json` | user macros (`{"macros": {"jump90": [{"action":"seek","args":[90]}]}}`) |
| `skins/*.dsf` | skins (bundled `./skins`, user skins folder, `--skin`) |

Config folders: Linux `~/.config/potluck_player/`, Windows `%APPDATA%\potluck_player\`, macOS `~/Library/Application Support/potluck_player/`, portable: empty `portable.flag` next to the program -> `./data/`. `app_id` is separate from the display name, so renaming never loses settings.

| ID | Requirement | Status |
| --- | --- | --- |
| CFG-1 | Layered load and merge | **Done** |
| CFG-2 | Versioned schema (`"schema": 1`), errors reported with file and line, defaults continue | **Done** |
| CFG-3 | Hot reload: menu, `Ctrl+Alt+R`, `--reload` | **Done (code read)** |
| CFG-4 | `--print-config` | **Done** |
| CFG-5 | Unknown keys preserved on save | Planned (unverified; check `Config.save_hotkeys`) |

## 5. Functional requirements

### 5.1 Playback core
| ID | Requirement | Status |
| --- | --- | --- |
| PB-1 | Any mpv-supported file or URL | Done |
| PB-2 | Play/pause, stop, seek, click-to-seek slider | Done |
| PB-3 | Volume 0-130 %, mute, speed 0.1-8x | Done |
| PB-4 | Frame step, screenshot to file and clipboard | Done |
| PB-5 | Resume per file; finished files do not resume | Done |
| PB-6 | Audio/subtitle track menus, external subtitles, aspect override | Done |
| PB-7 | Subtitle toggle, subtitle and audio delay | Done |
| PB-8 | Always-on-top, minimize/maximize, fullscreen with idle-hide | Done (no always-on-top on Wayland) |
| PB-9 | Picture keys: mirror, flip, brightness, contrast, saturation, hue, **reset** | Done (0.7): `W E R T Y U I O`, `Ctrl+Z`, `Ctrl+V`, `Q` resets all five picture values |
| PB-10 | Fullscreen reveals both top and bottom chrome | Planned (3.1.2) |

### 5.2 Playlist and navigation
| ID | Requirement | Status |
| --- | --- | --- |
| PL-1 | Playlist panel, add files/folders/URLs, drag-and-drop | Done |
| PL-2 | Repeat off/one/all, shuffle | Done |
| PL-3 | Bookmarks per file (add, next, previous, clear) | Done |
| PL-4 | Bookmark list window (`H`) | Done (code read) |
| PL-5 | Save/load playlists (`.m3u8`) | Done (code read) |
| PL-6 | File navigator (F12) | Planned |

### 5.3 Advanced control bar (skin-driven)
| ID | Requirement | Status |
| --- | --- | --- |
| BAR-1 | Layout, sprites, tooltips, command ids from skin XML | Done |
| BAR-2 | Four info pages (elapsed, remaining, bitrate, A-B) | Done |
| BAR-3 | Right-click a button runs `AltCmdID` | Done |
| BAR-4 | Skin command-id -> action table as data | Unverified (not found in `defaults/`; check `dsfskin.py`) |
| BAR-5 | Skin recovery after hide | Done (code read), see 3.1.4 |
| BAR-6 | Skin text colour themes and other skin XMLs (audio, mini, child, playlist) | Planned (popup colours are already sampled from the skin, see 3.1b.2) |

### 5.4 Single instance and command line
| ID | Requirement | Status |
| --- | --- | --- |
| CLI-1 | Opening a file sends it to the running instance | Done (README: verified on Ubuntu) |
| CLI-2 | `--skin --config --renderer --enqueue --fullscreen --slim --reload --print-config --list-actions --register-defaults --unregister-defaults --install --uninstall --self-test --version` | Done |

### 5.5 Functions (action registry)
`actions.py` is the single list; each action has an id, a description and an argument spec shown by `--list-actions`. Macros from `commands.json` can be used anywhere an action id is. The `mpv` action runs mpv commands only (`run`, `subprocess`, script commands are blocked).

| Group | Actions | Status |
| --- | --- | --- |
| Transport | `toggle_pause stop prev next seek seek_fraction seek_start goto` | Done |
| Audio | `volume set_volume toggle_mute audio_sync toggle_eq toggle_normalize audio_menu` | Done |
| Speed | `speed set_speed speed_reset` | Done |
| Video | `frame_forward frame_back screenshot screenshot_clipboard filter control_box aspect_cycle mirror flip_vertical brightness contrast saturation colour image_reset` | Done (`image_reset` unbound) |
| Subtitles | `toggle_subs sub_sync open_sub sub_menu` | Done |
| Loop and marks | `ab_start ab_end ab_reset ab_toggle bookmark_* cycle_repeat shuffle_toggle` | Done |
| Files and playlist | `open_files open_folder open_url close_file toggle_playlist playlist_save playlist_load` | Done; `file_navigator` Planned |
| Window | `toggle_fullscreen leave_fullscreen toggle_slim toggle_chrome toggle_on_top minimize maximize restore cycle_page quit` | Done |
| App | `preferences about skin_next skin_set reload_config register_defaults unregister_defaults mpv` | Done |

## 6. Hotkeys
Defaults ship in `defaults/hotkeys.json`; a binding with the same `action`+`args` replaces the default; an empty `keys` list unbinds. Key names are `QKeySequence` text. Editor: F5 > Keyboard (flat table, conflict check on Save, reset to defaults).

| ID | Requirement | Status |
| --- | --- | --- |
| HK-1 | Built-in defaults plus user override | Done |
| HK-2 | Several keys per action, one action per key | Done (duplicates reported at startup) |
| HK-3 | Scopes `app` / `player` / `fullscreen` | Planned (all bindings are application-wide, see F-7) |
| HK-4 | In-app editor: edit keys, conflict warning, reset | Partial (text entry, no press-key capture, no per-row reset) |
| HK-5 | PotPlayer parity pass | Partial: only `Q` (3.1.1) and the deliberate deviations below remain |
| HK-6 | System-wide media keys (MPRIS, SMTC, MediaRemote) | Planned |

**Current mapping vs PotPlayer** (PotPlayer column comes from a third-party list, tutorialtactic.com, April 2026, which contradicts itself on `Q`; verify on a real install)
| Group | PotPlayer | potluck_player now | Status |
| --- | --- | --- | --- |
| F1 to F7 | About, folder, files, close, preferences, playlist, equalizer | same | Done |
| F12 | File navigator | none | Planned |
| Transport | Space, Enter, Esc, arrows, PgUp/PgDn, Backspace, G | same | Done |
| Extras | none | `Ctrl+Left/Right` seek 30 s, `M` mute | Kept |
| Speed | `C` `X`, reset `Z` | `C` `X`, reset `Q` and `Z` | Partial (3.1.1) |
| Image reset | `Q` (per feedback) | none | Partial (3.1.1) |
| Subtitles | `L`, `<` `>` +-0.5 s, `/` | same (also `Shift+,` `Shift+.`) | Done |
| Audio | `A`; sync Shift+`<` `>` +-0.05 s | `A`; sync `Ctrl+,` `Ctrl+.` +-0.05 s | Deliberate deviation (Shift+`<` is the subtitle key) |
| Picture | `Ctrl+Z` `Ctrl+V` `J`, `W E R T Y U I O` | same | Done |
| Filters | `Ctrl+B` `Ctrl+N` `Ctrl+M` | same; slim mode moved to `Ctrl+Alt+M` | Done |
| Bookmarks, A-B | `P` `H`, `[` `]` `\` | same; `\` clears and restores the points | Done |
| Screenshot | `Ctrl+E`, `Ctrl+C`; burst `Ctrl+G` | `Ctrl+E`, `Ctrl+C`; no burst | Burst Planned |
| Project extras | none | `Ctrl+T` on top, `Ctrl+Q`, `Ctrl+U`, `Ctrl+R`, `Alt+H`, `Ctrl+Tab`, `Ctrl+Shift+S` skin on/off, `Ctrl+K` control panel, `Ctrl+Alt+S` next skin, `Ctrl+Alt+R` reload, `Ctrl+Shift+B/F` | Kept |

## 7. Mouse
| Gesture | Action | Status |
| --- | --- | --- |
| Click video | `toggle_pause` | Done |
| Double-click video | `toggle_fullscreen` | Done |
| Wheel | `volume` +-5 | Done |
| Right-click | context menu or the skin button's alternate command | Done |
| Title bar drag / double-click, edge drag | move, maximize, resize | Done (Wayland unverified) |
| Middle, X1, X2, Ctrl+wheel | supported in `mouse.json`, **unbound by default** | Planned (F-3) |

Gestures: `click double middle right x1 x2 wheel_up wheel_down`, with `ctrl+` `shift+` `alt+` prefixes for the wheel.

## 8. Branding
| ID | Requirement | Status |
| --- | --- | --- |
| BR-1 | Name, title format and about text from `branding.json` | Done (code read) |
| BR-2 | App icon from SVG/PNG/ICO/ICNS | Done (SVG default) |
| BR-3 | UI icon overrides for the plain Qt controls | Partial (`icons.ui` key exists, empty by default) |
| BR-4 | Icon lookup: JSON path, user dir, theme, built-in; silent fallback with warning | Unverified |
| BR-5 | Build tools read the same file (installer, `.desktop`, `.app`, shortcut) | Done for Linux and Windows scripts; macOS unverified |
| BR-6 | `tools/make_icons.py` makes PNG/ICO/ICNS from one master | Done |

## 9. Skins
| ID | Requirement | Status |
| --- | --- | --- |
| SK-1 | Search paths: bundled, user dir, `--skin FILE` | Done |
| SK-2 | Skin menu with Default (Qt), apply live, remember choice | Done (code read) |
| SK-3 | Switch without restart or interrupting playback | Done (code read); blocked while fullscreen |
| SK-4 | Add skin... copies a validated `.dsf` | Done (Preferences > Skins) |
| SK-5 | `skin_next`, `skin_set` | Done |
| SK-6 | Validation and a visible message on a broken skin | Done (`report()` message); Main.png/VideoSkin.xml checks unverified |
| SK-7 | Skin metadata in the menu | Planned |
| SK-8 | Per-skin hotkey overrides | Planned |
| SK-9 | Non-PotPlayer skin formats | Planned (open question 2) |
| SK-10 | Original built-in default skin with configurable accent | **Done** (`defaultskin.py`, Preferences > Appearance) |
| SK-11 | Accent/hue remap for third-party `.dsf` skins at load time | Planned |
| SK-12 | Load JetAudio `.jsk` skins (main window) | **Done** (verified on one real skin; sub-windows other than Main Planned) |
| SK-13 | Load Winamp classic `.wsz` skins | Partial (loader written, only tested with a generated skin) |
| SK-14 | Load VLC skins2 `.vlt` | Planned |
| SK-15 | Built-in original compact audio skins: Potluck Audio and Potluck Bar (slim JetAudio-style bar) | **Done** |

## 10. Default app for media files
| ID | Requirement | Status |
| --- | --- | --- |
| FA-1 | Extension groups in `associations.json`, user can toggle groups | Done (file); per-extension UI Planned (3.1.3) |
| FA-2 | Preferences button plus `--register-defaults` / `--unregister-defaults` | Done |
| FA-3 | Per-user, no admin (MSI is the per-machine exception) | Done |
| FA-4 | Double-click opens in the running instance | Done on Linux (tested); others untested |

| OS | Mechanism | Limit |
| --- | --- | --- |
| Linux | `.desktop` + `mimeapps.list`, per user | Some desktops want one confirmation |
| NixOS | `programs.potluck.defaultForMedia` (flake module) | Declarative only |
| Windows | HKCU ProgID + Capabilities, opens Default apps | No silent default change |
| macOS | Info.plist document types; prints Finder steps or uses `duti` | No silent default change |

## 11. Build and distribution
| ID | Requirement | Status |
| --- | --- | --- |
| PKG-1 | One version in `pyproject.toml` | Done |
| PKG-2 | Linux AppImage, `.deb`, `.tar.gz`; container build for older glibc | **Done** (built + install-tested on Ubuntu 24.04). Flatpak Planned |
| PKG-3 | Windows `setup.exe`, `.msi`, portable zip with `libmpv-2.dll` | Partial: script parses, libmpv asset confirmed, `.iss`/`.wxs` generated; never run on Windows. WiX pinned to 5.0.2 |
| PKG-4 | macOS `.app` in `.dmg`, signed and notarized | Partial: `packaging/macos/build.sh`, not run |
| PKG-5 | Nix: package, dev shell, NixOS and home-manager modules with `defaultForMedia` and `package` options | Partial: attributes verified against nixpkgs, syntax parsed, **not built** |
| PKG-6 | CI on tags builds all targets, checksums, smoke tests | Partial: `build.yml` written, not yet run |
| PKG-7 | Branding applied at build time | Done (`tools/brand.py`, `branding.override.json`) |
| PKG-8 | Skin artwork never bundled | Done by policy; add a CI check |
| PKG-9 | Package available in nixpkgs | Partial: draft `packaging/nixpkgs/package.nix`; needs license decision, tag, maintainer entry, PR |

## 12. Non-functional requirements
| Area | Requirement |
| --- | --- |
| Performance | No blocking mpv calls on the UI thread; 1080p30 with hardware decoding where available; software renderer fine for HD |
| Security | Skins read from zip in memory with size caps; JSON schema-validated; the `mpv` action blocks `run`/`subprocess`/scripts |
| Accessibility | Every action reachable by keyboard; tooltips on bar buttons; Default (Qt) skin as fallback |
| Compatibility | Linux X11 and Wayland, Windows 10/11, macOS 12+, NixOS |
| Licensing | **GPL-3.0-or-later** (decided 1 Dec 2026): libmpv builds are usually GPL, PySide6 is LGPL, both compatible; third-party list in `THIRD_PARTY.md`; skin artwork never bundled |
| Privacy | No telemetry; config stays local |

## 13. Milestones
| Milestone | Scope | Exit criterion | Status |
| --- | --- | --- | --- |
| M1 Config and core | CFG, hotkeys, mouse, registry | A key remapped in JSON works after `--reload` | **Done** |
| M2 Parity and fixes | `Q` rebind (done), fullscreen top bar, skin recovery, stale labels (done), mouse defaults (F-3) | No Partial rows in section 6 except deliberate deviations | Open: 3.1.2, F-3, parity check against real PotPlayer |
| M3 Preferences and branding | Playback, Advanced, extension checkboxes, skin preview, grouped keyboard list | Settings match PotPlayer depth; rename and re-icon through JSON only | Partial |
| M3b Skin integration | popup theming (done), playlist tab (done), PlayList.png-based list art, skin text colour themes (BAR-6) | Popups look like the skin on a second skin too | Partial |
| M4 Packaging and CI | Run the new workflow; first Windows, Nix, macOS builds | Tagged release publishes all artifacts and smoke tests pass | Partial: Linux done; Windows, Nix, CI unrun |
| M5 Hardening | Real-GPU, Wayland, license decision | Risks below closed | Open |

## 14. Risks and open questions
| Risk / question | Impact | Mitigation |
| --- | --- | --- |
| Only the software renderer was tested; GPU picture may be black/flipped on some GPUs | Broken video | Keep `--renderer`, env switches; real-GPU test (M5) |
| PotPlayer defaults come from a self-contradicting third-party list | Wrong parity keys | Verify on a real PotPlayer install |
| Windows, macOS, Nix builds never run | Targets may not build | Push to GitHub and read the first workflow run; fix, repeat |
| WiX major versions change licensing/EULA steps | `.msi` build may fail | Pinned to 5.0.2 in docs and CI |
| Wayland frameless move/resize unverified | Window feels broken | Test GNOME and KDE; native-frame fallback |
| libmpv licensing | Distribution obligations | Decided: GPL-3.0-or-later; ship source offer / link in releases |
| OQ-1 | Project license? | **Closed: GPL-3.0-or-later** |
| OQ-5 | Final project name | **Closed: Potluck Player** |
| OQ-6 | Third-party skin author's permission to ship a modified BlackBoxVFD | **Closed: not needed**, the bundled default skin is original (Potluck VFD) |
| OQ-2 | Support non-PotPlayer skin formats? | Owner |
| OQ-3 | Implement hotkey scopes (HK-3) or drop them? | Owner |
| OQ-4 | Delete `PRD V0.1.md` and `.working.basic.backup/`? | Owner |

## 15. Acceptance criteria
1. Pressing `Q` resets brightness, contrast, saturation, gamma and hue; `Z` resets speed; `hotkeys.json` has no duplicate keys.
2. In fullscreen, moving the mouse to the top edge shows the title bar buttons; the bottom edge shows the bar; both hide after the idle timeout.
3. After "Skin on/off", the skin returns via `Ctrl+Shift+S` and via the right-click menu, also after a fullscreen round trip.
4. F5 shows Playback, Keyboard, Skins, Files (per-extension checkboxes) and Advanced tabs; changes persist across restarts.
5. Editing `hotkeys.json` and running `--reload` changes behavior with no code edit; conflicts print a warning.
6. Renaming the app and icon through `branding.json` changes the title, About box, launcher and installer names, and keeps saved settings.
7. After `--register-defaults` on Linux, double-clicking `.mkv`, `.mp3`, `.flac` opens in the running instance.
8. A tagged release produces a Linux AppImage, .deb and tar.gz, Windows setup.exe/.msi/zip, macOS dmg and a Nix build, each of which launches and exits cleanly in CI; the Linux packages also pass `tests/test_doubleclick.sh`, Windows passes `tests/test-installer.ps1`.
9. On NixOS, `programs.potluck = { enable = true; defaultForMedia = true; }` makes `xdg-mime query default video/mp4` print `potluck_player.desktop` after a rebuild.
