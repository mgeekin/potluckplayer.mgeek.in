# SKILLS.md

**Purpose**: repeatable, safe recipes for changing this codebase. Each skill is a commented script/checklist: read the comments, run or apply the steps in order.
**Status of the repo these were written against**: v0.4.0 (build work of PRD 0.6 included). Skills 1-3 map to the open items in `PRD.md` section 3.1.

---

## Skill 1: Rebind keys to match PotPlayer (Q done in 0.7)

State: `Q` = `image_reset`, `Z` = `speed_reset`, `F7` = `equalizer` are in `defaults/hotkeys.json` and covered by tests.
Remaining parity work is a check against a real PotPlayer install (the reference key list is third-party).

```bash
# 1. Edit potluck_player/defaults/hotkeys.json; same action+args replaces a default, "keys": [] unbinds
# 2. A key may belong to one action only; the test suite fails on duplicates and on actions without a_<action> in app.py
QT_QPA_PLATFORM=offscreen pytest tests/test_config.py -q
# 3. Update the README hotkey table and PRD section 6 in the same commit
```

---

## Skill 2: Fullscreen top-bar reveal and skin recovery (PRD 3.1.2 + 3.1.4)

State today: `on_mouse_move` only reveals the bottom controls. `enter_fs` hides every widget in `self.chrome`. Skin recovery by `Ctrl+Shift+S` (ApplicationShortcut) and right-click on the video already works by code reading; two gaps remain (see below).

```bash
# --- A. Top reveal (potluck_player/app.py) ---
# Pattern to copy: the bottom bar is reparented into self.view in enter_fs() and positioned
# by place_overlay(); do the same for the title bar.
#   enter_fs():     self.titlebar.setParent(self.view); keep borders hidden
#   place_overlay(): self.titlebar.setGeometry(0, 0, self.view.width(), self.titlebar.height()); raise_()
#   leave_fs():     put it back into its original layout slot (mirror what is done for self.controls)
# on_mouse_move(x, y) in fullscreen:
#     top_zone    = y < self.view.height() * 0.15      # tunable, keep as a named constant
#     bottom_zone = y > self.view.height() * 0.85
#     show titlebar on top_zone, controls on bottom_zone, restart self._idle
# hide_idle(): hide the title bar too, but not while self.titlebar.underMouse()
# Plain (non-skin) mode uses PlainTitleBar; make sure the same code path handles it.

# --- B. Skin recovery gaps ---
# 1) Add a context-menu item so the way back is discoverable (context_menu(), near the Skin submenu):
#       m.addAction("Skin on/off\tCtrl+Shift+S", lambda: self.do("toggle_chrome"))
# 2) leave_fs() calls w.show() for all chrome even if the user had hidden it before fullscreen.
#    Remember the state: self._chrome_hidden = not self.titlebar.isVisible() before enter_fs,
#    and only re-show chrome in leave_fs() when it was visible.

# --- C. Verify (needs a display) ---
QT_QPA_PLATFORM=xcb LIBGL_ALWAYS_SOFTWARE=1 xvfb-run -a python tests/smoke_gui.py clip.mp4
# manual: Enter -> mouse to top edge -> minimize/close appear; Esc leaves;
#         Ctrl+Shift+S hides skin, right-click video -> Skin on/off brings it back
```

---

## Skill 3: Overhaul the Preferences dialog (PRD 3.1.3, status: Partial)

State today (`a_preferences` in `app.py`): 3 tabs. **Keyboard** (flat table, Save / Reset), **Skins** (list, Apply, Add skin...), **Files and config** (extension list as text, register / unregister, config path, reload). Missing: Playback, per-extension checkboxes, Advanced, skin preview, grouped keyboard list.

```bash
# Keep the existing QDialog + QTabWidget. Add or extend tabs in this order (each is independently shippable):

# 1) Keyboard: group rows by actions.py group (use actions._A[aid][0]) with a QTreeWidget or
#    section header rows. Keep the save() conflict check; add a "Clear key" button per row.

# 2) Playback (new tab). Store with self.settings (QSettings), never in hotkeys.json:
#      resume (bool)            -> already implemented as resume-position; expose the toggle
#      sub_autoload (bool)      -> map to mpv sub-auto
#      audio_device (combo)     -> fill from mpv "audio-device-list", set mpv audio-device
#      default_volume (slider)  -> currently the last volume is saved in closeEvent
#    Apply on "Save", and also on startup where the value is read.

# 3) Skins: add a preview (render Main.png from the selected skin via dsfskin.Skin) and a
#    "Set as default" that writes default_skin into branding.json through config.py.

# 4) Files: one QCheckBox per extension from associations.json groups. Save to the user's
#    associations.json (add a Config.save_associations() next to save_hotkeys()), then call
#    a_register_defaults(). Windows/macOS: keep the "confirm in OS settings" message.

# 5) Advanced: extra mpv options (list of "key=value", applied with self.mpv.command("set", ...)
#    after the actions.MPV_BLOCKED check), config-folder button, "Reload config".

# Rules: every new setting that is data belongs in a JSON file under config.py; UI-only state in QSettings.
# Verify:
pytest tests/test_config.py
QT_QPA_PLATFORM=offscreen python -c "from potluck_player import app"   # import check without a display
```

---

## Skill 4: Add or change a hotkey or mouse binding (general)

```bash
# Keys:   potluck_player/defaults/hotkeys.json   { "action": ..., "args": [...], "keys": [...] }
# Mouse:  potluck_player/defaults/mouse.json     { "gesture": ..., "action": ..., "args": [...] }
#         gestures: click double middle right x1 x2 wheel_up wheel_down (+ ctrl+/shift+/alt+ for wheel)
# Rule:   same action+args as a default replaces it; empty keys [] unbinds it.
# Rule:   a key may belong to one action only. Search before adding:
grep -n '"Ctrl+M"' potluck_player/defaults/hotkeys.json
# Rule:   if you move a key, update the visible labels that still mention it:
grep -n 'Ctrl+M\|Ctrl+Alt+M' potluck_player/app.py README.md   # slim mode label is stale today
pytest tests/test_config.py && python -m potluck_player --list-actions | head
```

---

## Skill 5: Add a new action to the registry

```bash
# 1) potluck_player/actions.py : add ("my_action", ["number"], "one-line description") to the right _g(group, [...])
#    argspec items: "number" | "string"; a trailing "*" means "more of the previous kind"
# 2) potluck_player/app.py      : def a_my_action(self, value):  ...
#       mpv property:  setattr(self.mpv, "brightness", v)      mpv command:  self.mpv.command("seek", 5)
#       user feedback: self.osd("text")
# 3) Optional default key in defaults/hotkeys.json (see Skill 4)
# 4) Verify
python -m potluck_player --list-actions | grep my_action
pytest tests/test_config.py
# 5) Add the action to the PRD.md function table (section 5.5) and README if user-facing
```

---

## Skill 6: Build, package and test installs

Detailed walkthrough with troubleshooting: `developer_tutorial.md` sections 5-8.

```bash
# --- Linux (verified) ---
./build-linux.sh [appimage|deb|tarball]        # REFREEZE=1 to rebuild the PyInstaller bundle; NixOS routes to the container
./build-linux-container.sh                     # docker/podman, Ubuntu 22.04
xvfb-run -a -s "-screen 0 1280x800x24" tests/test_doubleclick.sh appimage   # also: tarball | deb (deb needs root)

# --- Nix (syntax + attributes checked, not built) ---
./build-nixos.sh [install|run|check]
# New dependency -> flake.nix (dependencies / buildInputs) AND shell.nix. Never add a shellHook that starts the app.
# Version lives ONLY in pyproject.toml (flake.nix reads it).

# --- Windows (parsed and generated, not run on Windows) ---
# PowerShell:  .\build-windows.ps1 -Msi ; .\tests\test-installer.ps1 -Msi
# New extension -> defaults/associations.json, then:
python tools/gen_desktop.py && python tools/gen_iss.py && python tools/gen_wxs.py
pytest tests/test_windows_registry.py tests/test_config.py      # registry model + .desktop sync

# --- macOS (never run) ---
packaging/macos/build.sh                       # SIGN_ID / NOTARY_PROFILE enable signing

# --- CI ---
# .github/workflows/build.yml: push/PR runs tests + Linux + Windows + Nix + macOS; a v* tag publishes a release.
# Do NOT bundle skins/*.dsf in any package (artwork rights).
```

---

## Skill 7: Keep the docs in sync (do this in every PR)

```bash
# Hotkey/behavior change   -> README.md (headline keys table) + PRD.md (status tables) + this file if a recipe changed
# New or moved file/class  -> AGENTS.md sections 2 and 3
# PRD status words         -> Done (implemented and tested) | Partial | Planned; say HOW it was verified
#                             (unit test, code read, GUI run). Never mark Done from reading code alone for GUI behavior.
# Version bump             -> pyproject.toml, then the PRD header line
# Do not edit "PRD V0.1.md" (archived draft)
git diff --stat   # docs touched whenever app.py/defaults/ changed?
```

---

## Skill 8: Make a new widget follow the skin theme / change the playlist tab

```bash
# Popups: create dialogs as QDialog(self) (parent = Player). They inherit the stylesheet built from the skin
# (dsfskin.Skin.theme() -> app.make_qss). Never hard-code colours; if a widget type is unstyled, add a rule to make_qss()
# using the placeholders {bg} {panel} {menu} {border} {hover} {text} {accent} {on_accent}.
# Try another skin's palette without the GUI:
python -c "from potluck_player import dsfskin; print(dsfskin.Skin('skins/Other.dsf').theme())"
# Screenshot the whole UI offscreen to review the result (see developer_tutorial.md section 12)

# Playlist tab: dsfskin.PlaylistTab. Sprites come from the skin XML (CMD_ATTACH_WINDOW_OPEN / CMD_PLAYLIST_WINDOW_CLOSE buttons),
# 4 states per strip; if a skin lacks them the plain accent-coloured tab is drawn. Zone size: PlaylistTab.ZONE_W / ZONE_H.
```

## Skill 9: Submit the package to nixpkgs

```bash
# Blocked until: a license is chosen (LICENSE file, pyproject, meta.license), a release tag exists, you have a maintainer entry.
# Then follow developer_tutorial.md section 11 with packaging/nixpkgs/package.nix. Keep it in sync with flake.nix (mkPackage).
```

## Skill 10: Re-brand or recolour a skin; change the logo or icons

```bash
# Logo master: potluck_player/assets/icon.svg -> re-render icon-48.png / icon-256.png (QSvgRenderer) and run tools/make_icons.py
# Plain-skin icons: potluck_player/icons.py (_draw, NAMES) + Player._ICON_NAME in app.py
# Built-in skin: potluck_player/defaultskin.py (build(accent) draws every sprite and writes VideoSkin.xml). Change art or layout there.
# Accent: Player.accent()/set_accent(), Preferences > Appearance, branding.json "accent".
# Third-party skin copy: python tools/rebrand_skin.py SRC.dsf --name Violet [--accent #hex] [--logo my.svg] [--title "..."] [--hue DEG | --no-recolor]
#   Never commit or bundle the output (artwork rights); the app starts without it (branding.json default_skin is optional).
# Verify visually without a display:
QT_QPA_PLATFORM=offscreen python - <<'PY'
import tempfile; from PySide6.QtWidgets import QApplication; from potluck_player import config, app
q = QApplication([]); w = app.Player(config.Config(tempfile.mkdtemp()), "Potluck VFD", "sw"); w.show(); q.processEvents(); w.grab().save("/tmp/ui.png")
PY
```

## Skill 11: Rename the project

```bash
# Follow BRANDING.md section 4. Keep branding.json "app_id" unchanged so users keep their settings.
grep -rIl "potluck_player" . --exclude-dir=.git --exclude-dir=.venv-build --exclude-dir=dist
```
