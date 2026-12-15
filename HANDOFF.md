# HANDOFF: Potluck Player

*Updated 13 Dec 2026 (see section 0; earlier: 11 Dec Potluck Bar skin, 10 Dec skin formats). Replaces the handoff of 9 Dec. Owner and maintainer: Prateek Raj Gautam <prateekrajgautam@gmail.com>.*

## 0. Update of 13 Dec 2026 (read this first)

**Addresses (now real):** source `https://github.com/mgeekin/potluckplayer.mgeek.in`, website `https://potluckplayer.mgeek.in/` (GitHub Pages from `/docs`, `docs/CNAME` added). Applied in `pyproject.toml`, `branding.json`, `flake.nix`, `package.nix` (owner `mgeekin`, repo `potluckplayer.mgeek.in`), the Inno Setup and deb metadata, the website and the docs. Flake URL: `github:mgeekin/potluckplayer.mgeek.in`. The maintainer entry for nixpkgs still uses the handle `prateekrajgautam` (personal account, **unconfirmed**).

**Done in this stretch**
1. **CI test failure fixed.** The runner had PySide6 but no `libEGL.so.1`; `pytest.importorskip` does not skip on that `ImportError`, so 4 tests failed. Now a `_need()` helper skips cleanly, and the `tests` job installs `libegl1 libgl1 libxkbcommon0 libfontconfig1 libdbus-1-3 libglib2.0-0 libmpv2` so they really run. Verified by simulating the failure locally (16 pass, 7 skip, 0 fail) and normally (27 pass). This simulation also exposed two more tests that would have failed on the runner; fixed.
2. **Download links after every build.** `tools/update_artifacts.py` (hashes the built files, writes `docs/artifacts.json`, fills the README table between `<!-- ARTIFACTS:START/END -->`). CI job `publish` (replaces the old `release` job): push to main -> pre-release `nightly` (deleted and recreated so URLs stay stable); push of a `v*` tag -> normal release; then commits `docs/artifacts.json` and `README.md` with `[skip ci]`. The website shows the JSON as buttons (grouped by platform, with size and file name) and **falls back to fixed "Latest release / All releases" buttons** when the JSON is empty, broken, missing or unreachable (all four cases tested in Chromium). The README keeps a permanent release-page link next to its table, so if the table cannot be updated the release page is the answer (as requested).
3. New tests `tests/test_artifacts.py`; 27 tests pass.

**Not verified:** the `publish` job itself has never run on GitHub (the `gh release` commands, the commit/push and a protected main branch); I only ran its shell steps and the script on fake files. Packages themselves were **not rebuilt** (see section 2). The sandbox was reset during this stretch and the repo was restored from `potluck-player.zip`; the tests were re-run after restoring.

**One-time setup you must do on GitHub / DNS:** Settings > Pages > branch main, folder `/docs`, custom domain `potluckplayer.mgeek.in`, Enforce HTTPS; DNS `CNAME potluckplayer -> mgeekin.github.io`; make sure Actions may write (Settings > Actions > General > Workflow permissions: read and write). Steps in `developer_tutorial.md` section 15.

## 1. What this project is

**Potluck Player**: a skinnable media player for Linux, Windows and macOS, inspired by KMPlayer and Daum PotPlayer. Python 3.10+, PySide6 (Qt 6), libmpv. License **GPL-3.0-or-later**. Command **`potluck`**; Python package, config folder and app id `potluck_player`; repo and site slug `potluck-player` (GitHub account assumed `prateekrajgautam`, **unconfirmed**).

Read first: `AGENTS.md` (repo map), `developer_tutorial.md` (how it works, every platform build), `PRD.md` (requirements, status, changelog), `SKILLS.md` (recipes), `BRANDING.md` (name and license reasoning). The `handoff/files/` folder of this delivery supersedes the one from the previous handoff.

## 2. Current state

| Area | State | Evidence |
| --- | --- | --- |
| **JetAudio `.jsk` skins** | **Working** (Main window): background, 65 buttons with hover/pressed states, seek and volume sliders, title and time | real skin `Default_Gray_v3.jsk` rendered offscreen **and in the frozen Linux build under Xvfb, playing a file** |
| **Winamp `.wsz` skins** | loader written | **only tested with a skin generated for the test** (no real skin reachable); layout constants come from the published classic-skin format |
| **VLC `.vlt` skins** | recognised, **not supported** (message, current skin kept) | unit test |
| **Potluck Audio** and **Potluck Bar** (original compact audio skins; the bar is a slim JetAudio-style strip, 560x58) | working, accent-aware; bar: Play click toggles pause, a click at 75% on the seek line jumps to 75% | screenshots + offscreen run. Not yet in a rebuilt package |
| Skin switching incl. audio skins, hotkeys in audio mode, starting directly in an audio skin | working | end-to-end offscreen test; zero exceptions at audio-skin startup after the fix below |
| Settings and hotkeys from the PotPlayer configuration (`settings.json`, extension lists, playlists, `Z`/`Delete`/`Shift+Delete`, add-to-playlist) | working | offscreen run + unit tests (previous handoff sections 3 and 6) |
| Unit tests | **27 pass**: `QT_QPA_PLATFORM=offscreen pytest tests/test_config.py tests/test_windows_registry.py` | |
| Linux AppImage / .deb / .tar.gz | built and install-tested earlier (15/15 each) | **NOT rebuilt since the skin-format code and the latest fixes.** Only a frozen bundle built **before the final bug fix** was run |
| NixOS | package built and installed by the maintainer earlier (before the `potluck` rename, the uninstall script and `olefile`) | flake/shell/package edited for `olefile`, **syntax-checked only**; `py.olefile` confirmed to exist in nixpkgs-unstable |
| Windows installer | scripts parse; BCJ2 extraction chain fixed and tested on the real archive (tar and 7-Zip branches) | **never run on Windows**; the `7zr.exe` download branch is untestable here |
| Linux container build | fixed (`libpython3.X`) | not run (no Docker here) |
| macOS, CI on GitHub, GPU renderer, Wayland | never verified | |
| Website `docs/` | built, reviewed in Chromium; download buttons from `artifacts.json` with release-page fallback tested | Pages and domain not switched on yet |

## 3. What happened since the previous handoff

1. **Other players' skin formats** (the main open item last time):
   - `potluck_player/skinformats/` (new): `model.py` (format-neutral `AudioSkin` + `Gadget`), `jetaudio.py`, `winamp.py`, `potluckaudio.py`, `audiowindow.py` (`AudioSkinWindow`), `__init__.py` (dispatcher + VLC message).
   - JetAudio format (decoded, verified against all 1686 bundled files): OLE2 compound file (`olefile`) with `MAIN.JSB` (bitmap bundle: `u32 version | u32 count | u32 data_offset`, entries at `12 + 520*k` = `[u32 size][516-byte UTF-16LE path]`, data concatenated from `data_offset`) and `MAIN.JSC` (ANSI skin script: gadgets with `Type`, `ID`, `PosX/PosY`, `Bitmap<N>_Normal|Hovered|Pressed`; sliders with `Bitmap_Background`, `Bitmap1_Normal` fill and `Offset`; text gadgets with font and `Color_Normal`). Magenta is transparent. Details in the docstrings of `jetaudio.py` and `tools/inspect_jsk.py`.
   - Integration in `app.py`: `discover_skins()` lists `.jsk/.wsz/.vlt` plus the built-in "Potluck Audio"; `set_skin_by_name()` routes audio skins to `_enter_audio()` / `_leave_audio()`; hotkey shortcuts live on `self.keys_host` (the visible window); new action `show_main_window`.
   - New dependency **`olefile`** (pyproject, flake, shell.nix, nixpkgs draft, CI, THIRD_PARTY.md).
2. **Bug found by running the frozen build, fixed in source**: with an audio skin as the startup skin the main window never builds its chrome, and handlers for volume, mute, speed, title and time raised `AttributeError` (`time`, `vol`, `b_mute`, `speed_lbl`, `titlebar`). All are guarded now; startup has zero exceptions. **The packaged bundle does not contain this fix yet.**
3. Documentation: README ("Other players' skins"), AGENTS, PRD (0.9.3, SK-12 to SK-15), THIRD_PARTY, CI.

## 4. Decisions and the reasons for them

| Decision | Why |
| --- | --- |
| One format-neutral `AudioSkin` model and one `AudioSkinWindow` | JetAudio, Winamp and VLC skins are all compact bitmap skins with absolute positions; one renderer means each new format is only a loader. The PotPlayer renderer (`dsfskin`) is specific to its fixed bar layout and was left alone |
| The audio window is a separate frameless top-level window; the Player main window **hides** while it is active | embedding it in the Player would mean reworking the Player's layout and window flags at runtime; the main window still exists for video, playlist and menus (the Playlist gadget or the right-click menu toggles it) |
| Hotkey shortcuts are re-created on `keys_host` (the visible window) | Qt disables shortcuts whose parent widget is hidden. Verified: all shortcuts are parented to the audio window and the Space handler pauses |
| Magenta transparency by editing **raw pixels** (`jetaudio.transparent`) | `QPixmap.setMask`/`QBitmap` produced an **inverted** mask on the offscreen platform (only the magenta corners were drawn). Setting alpha directly is unambiguous |
| Draw all bitmap gadgets, inert when the player has no matching feature | keeps the skin looking like the original. Known cost: toggles with several state images (JetAudio BASS/TREBLE/X-FADE) draw state 0 on top of each other |
| JetAudio URL buttons are not drawn | they are vendor web links, not player features |
| **No spectrum analyzer**; the spectrum area shows an idle dot grid | mpv has no spectrum API; faking motion would mislead. A real one (audio filter plus analysis) is a separate project |
| Potluck Audio is original art inspired by JetAudio's layout | same reasoning as Potluck VFD: do not redistribute or imitate third-party artwork; JetAudio `.jsk` files are loaded only from the user's own files |
| VLC skins recognised but not implemented | no sample skin to verify a loader; guessing would ship untested code. The error path keeps the current skin |
| `olefile` as a dependency instead of a hand-written OLE2 reader | small, pure Python, BSD-2, in nixpkgs; OLE2 (FAT/mini-FAT chains) is easy to get subtly wrong |
| Carried over: GPL-3.0-or-later; name Potluck Player; command `potluck`; original default skin (Potluck VFD); accent as a parameter; no auto-update; artifact names from `app_id`; Windows libmpv via tar/7-Zip; nixpkgs `dontCheckRuntimeDeps` | reasons in `BRANDING.md` and the `PRD.md` changelog |

## 5. Rejected options (and why)

- **Subtly modifying BlackBoxVFD** or removing its branding to make it the default skin: still a derivative of artwork whose authors cannot be reached. Replaced by an original skin.
- **`py7zr`** to unpack libmpv: cannot read the BCJ2 filter (the maintainer's build failed; my earlier "works" claim had only listed the archive).
- **MIT/Apache license**: possible for our own code, but binaries bundle GPL libmpv, so they are GPL anyway.
- **`QBitmap`/`setMask` for transparent colours**: inverted on the tested platform.
- **Embedding the audio skin in the Player window**: shortcut and window-flag complications.
- **A fake animated spectrum**, **an auto-update check**, **telemetry**: against the project's no-surprise, no-network rule.
- **Calling Winamp/VLC "supported" from memory alone**: Winamp is written but labelled untested; VLC is not written.
- **Three-column install blocks on the website**: code was cut off; replaced by rows.
- The names `like_potplayer` / command `potluck_player`: replaced by `potluck`.

## 6. Open TODOs (priority order)

1. **Rebuild and re-test everything that ships**: Linux AppImage/.deb/.tar.gz (run `tests/test_doubleclick.sh` for each), NixOS (`./build-nixos.sh install`, then `uninstall`; the flake gained `olefile`), Windows (`build-windows.ps1 -Msi`, `tests\test-installer.ps1 -Msi`), the Linux container build, CI on GitHub. None was run after the skin-format work.
2. **Bar skin**: no resize or compact/expanded toggle between Potluck Bar and Potluck Audio; no scrolling title for long names. **Winamp**: get a real classic skin and compare (positions, the time digits and colon, repeat and shuffle sprites, volume frames); fix. Until then the README says "only tested with a generated skin".
3. **JetAudio fidelity**: multi-state toggles overlap (draw only the active state or hide alternates); more gadgets could be live (Rewind/FF hold, effect toggles, repeat A-B states, volume down/up); other script sections (`Playlist`, `Clock`, `Mixer`...) are not read; find out whether the 252 duplicate bundle paths differ (the tool keeps the last); check font/text attributes and slider `Offset` on skins other than Default_Gray_v3.
4. **VLC skins2 (`.vlt`)**: gzip'd tar with `theme.xml` (Theme, Bitmap, Window, Layout, Image, Button, Slider; actions like `playlist.play()`). Write a loader into the same `AudioSkin` model once a sample exists.
5. **Audio mode polish**: no HiDPI scaling, no window position memory, no auto-show of the main window when a video starts, no tooltips; Wayland behaviour of `startSystemMove` and translucent windows is unverified.
6. Still open from before: `video_window` (1280x638) unused; a "Recent files" menu from the stored history; Preferences for the `settings.json` keys; fullscreen top-bar reveal (PRD 3.1.2); Preferences overhaul (3.1.3); sparse mouse defaults; `playback.resume` only affects saving.
7. **GitHub**: push this tree, do the one-time setup in section 0, watch the first CI run (it also tests the `publish` job), tag `v0.4.0` for the first stable release. Confirm the personal handle used in `maintainers-entry.nix`. nixpkgs: tag, source hash, numeric GitHub id in `maintainers-entry.nix`, then `developer_tutorial.md` section 11 (`python3Packages.olefile` is already in the draft).
8. macOS build; GPU (OpenGL) renderer and Wayland verification.
9. Housekeeping: decide whether to delete `PRD V0.1.md` and `.working.basic.backup/`.

## 7. How to resume

```bash
unzip potluck-player.zip && cd repo        # the zip's root folder is named `repo`
python3 -m venv .venv && . .venv/bin/activate && pip install -e . pytest pillow
QT_QPA_PLATFORM=offscreen pytest tests/test_config.py tests/test_windows_registry.py -q      # expect 27 passed (the bar is covered by test_winamp_loader_and_audio_skin_and_vlc_message)
python tools/inspect_jsk.py SomeSkin.jsk | head                                              # JetAudio gadget list
# try an audio skin from source (skins folder, or --skin PATH):
mkdir -p ~/.config/potluck_player/skins && cp Default_Gray_v3.jsk ~/.config/potluck_player/skins/
python -m potluck_player --skin Default_Gray_v3 movie.mkv          # or right-click > Skin; "Potluck Audio" is built in
# offscreen screenshot of the UI: developer_tutorial.md section 12 (for an audio skin: AudioSkinWindow(player, skin).grab())
# Linux builds (each step < 5 minutes in this sandbox, run in the foreground):
REFREEZE=1 bash packaging/linux/freeze.sh && ./build-linux.sh tarball && ./build-linux.sh appimage && ./build-linux.sh deb
```
Sandbox constraints that bit this project: background processes are killed when a call ends; a call is limited to 300 s; the disk can fill during package tests (clear `/tmp/tmp.*`); the JetAudio sample skin was at `/mnt/user-data/uploads/Default_Gray_v3.jsk` (the test `test_real_jetaudio_skin_if_present` skips if it is missing; set `JSK_SAMPLE`).

## 8. Files changed since the previous handoff (final versions in `handoff/files/`)

```
potluck_player/skinformats/__init__.py       NEW  dispatcher, VLC message
potluck_player/skinformats/model.py          NEW  AudioSkin / Gadget
potluck_player/skinformats/jetaudio.py       NEW  .jsk loader (+ transparent())
potluck_player/skinformats/winamp.py         NEW  .wsz loader (untested on a real skin)
potluck_player/skinformats/potluckaudio.py   NEW  original compact audio skins: Potluck Audio + Potluck Bar (shared _Kit)
potluck_player/skinformats/audiowindow.py    NEW  AudioSkinWindow
potluck_player/app.py                        audio-skin integration (incl. the bar), keys_host, guards for a missing chrome (time, vol, b_mute, b_play, speed_lbl, titlebar)
potluck_player/actions.py                    + show_main_window
tests/test_config.py                         + skin-format tests (23 total)
pyproject.toml, flake.nix, shell.nix, packaging/nixpkgs/package.nix, .github/workflows/build.yml   olefile
THIRD_PARTY.md, README.md, AGENTS.md, PRD.md documentation
```
Everything else in the project state (files listed in the previous handoff) is included in `potluck-player.zip`.
