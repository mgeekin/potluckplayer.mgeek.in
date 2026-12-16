#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Prateek Raj Gautam <prateekrajgautam@gmail.com>
"""
potluck_player - a PotPlayer-style media player for Linux, Windows and macOS.
Stack: PySide6 (Qt 6) + libmpv (render API). Inspired by Daum PotPlayer for Windows.

Keys, mouse, branding and skins are data: see potluck_player/defaults/*.json and the README.
Debug env knobs: POTLUCK_PLAYER_DEBUG=1 (mpv log), POTLUCK_PLAYER_FLIP=0|1 (picture upside down?),
                 POTLUCK_PLAYER_RGBA=1 (picture black?), POTLUCK_PLAYER_BLOCK=1
"""
import json
import locale
import os
import random
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace

from PySide6.QtCore import QEvent, QPoint, QSettings, Qt, QTimer, Signal
from PySide6.QtGui import QAction, QActionGroup, QCursor, QIcon, QImage, QKeySequence, QOpenGLContext, QShortcut
from PySide6.QtOpenGLWidgets import QOpenGLWidget
from PySide6.QtWidgets import (
    QApplication, QCheckBox, QComboBox, QDialog, QFileDialog, QFormLayout, QHBoxLayout, QInputDialog, QLabel,
    QListWidget, QMenu, QMessageBox, QPushButton, QSlider, QStyle, QTabWidget, QTableWidget,
    QTableWidgetItem, QToolTip, QVBoxLayout, QWidget,
)


from . import actions, associations, config as cfgmod, defaultskin, dsfskin, icons, playlists, skinformats
from .skinformats import potluckaudio
from .skinformats.audiowindow import AudioSkinWindow
from .video import make_view

APP = "potluck_player"
MEDIA_EXT = {
    ".mp4", ".mkv", ".avi", ".mov", ".webm", ".flv", ".wmv", ".m4v", ".ts", ".mpg", ".mpeg",
    ".mp3", ".flac", ".ogg", ".opus", ".wav", ".m4a", ".aac", ".wma", ".ape",
}
SUB_EXT = "Subtitles (*.srt *.ass *.ssa *.sub *.vtt *.smi *.sup *.idx *.sbv *.ttml *.usf *.xss *.psb *.rt);;All files (*)"
SUBTITLE_EXT = {"ass", "idx", "psb", "rt", "sbv", "smi", "srt", "ssa", "sub", "sup", "ttml", "usf", "vtt", "xss"}
ENV = lambda n: os.environ.get("POTLUCK_PLAYER_" + n)

# Colours of every Qt widget that is not drawn by the skin itself (playlist, dialogs, menus, tooltips, plain control bar).
# With a skin loaded, Skin.theme() replaces these with colours sampled from the skin's artwork.
DEFAULT_THEME = {"bg": "#171a21", "panel": "#101217", "menu": "#1f232c", "border": "#3a4050", "hover": "#2b303c",
                 "text": "#d6dae3", "accent": defaultskin.DEFAULT_ACCENT, "on_accent": "#0d0a16"}
ACCENT_PRESETS = [("Violet", "#8b5cf6"), ("Blue", "#3b82f6"), ("Teal", "#14b8a6"), ("Green", "#22c55e"),
                  ("Amber", "#f59e0b"), ("Red", "#ef4444"), ("Pink", "#ec4899")]


def themed(accent):
    """DEFAULT_THEME with another accent colour (hover and text-on-accent follow it)."""
    from PySide6.QtGui import QColor
    c = QColor(accent)
    if not c.isValid():
        return dict(DEFAULT_THEME)
    t = dict(DEFAULT_THEME)
    bg = QColor(t["bg"])
    t["accent"] = c.name()
    t["hover"] = QColor(*(round(bg.getRgb()[i] + (c.getRgb()[i] - bg.getRgb()[i]) * 0.30) for i in range(3))).name()
    t["on_accent"] = "#0d0a16" if (0.299 * c.red() + 0.587 * c.green() + 0.114 * c.blue()) > 120 else "#ffffff"
    return t


def make_qss(t):
    return """
QWidget {{ background:{bg}; color:{text}; }}
QPushButton {{ background:transparent; border:none; padding:4px; border-radius:4px; }}
QPushButton:hover {{ background:{hover}; }} QPushButton:pressed {{ background:{accent}; color:{on_accent}; }}
QDialog QPushButton {{ background:{panel}; border:1px solid {border}; padding:4px 14px; border-radius:3px; }}
QDialog QPushButton:hover {{ border-color:{accent}; }} QDialog QPushButton:pressed {{ background:{accent}; color:{on_accent}; }}
QLabel#time {{ color:{accent}; font-family:monospace; }}
QSlider::groove:horizontal {{ height:5px; background:{panel}; border:1px solid {border}; border-radius:2px; }}
QSlider::sub-page:horizontal {{ background:{accent}; border-radius:2px; }}
QSlider::handle:horizontal {{ background:{text}; width:10px; margin:-5px 0; border-radius:3px; }}
QSlider::groove:vertical {{ width:5px; background:{panel}; border:1px solid {border}; border-radius:2px; }}
QSlider::add-page:vertical {{ background:{accent}; border-radius:2px; }}
QSlider::handle:vertical {{ background:{text}; height:10px; margin:0 -5px; border-radius:3px; }}
QListWidget, QTableWidget, QTreeWidget, QLineEdit, QComboBox, QSpinBox {{ background:{panel}; border:1px solid {border}; }}
QListWidget {{ border:none; border-left:1px solid {border}; outline:0; }}
QListWidget::item, QTableWidget::item {{ padding:3px 4px; }}
QListWidget::item:hover {{ background:{hover}; }}
QListWidget::item:selected, QTableWidget::item:selected {{ background:{accent}; color:{on_accent}; }}
QHeaderView::section {{ background:{menu}; color:{text}; border:none; border-right:1px solid {border}; padding:3px 6px; }}
QTabWidget::pane {{ border:1px solid {border}; top:-1px; }}
QTabBar::tab {{ background:{menu}; border:1px solid {border}; padding:5px 14px; margin-right:2px; }}
QTabBar::tab:selected {{ background:{panel}; border-bottom-color:{panel}; color:{accent}; }}
QCheckBox::indicator {{ width:13px; height:13px; border:1px solid {border}; background:{panel}; }}
QCheckBox::indicator:checked {{ background:{accent}; }}
QGroupBox {{ border:1px solid {border}; margin-top:8px; padding-top:6px; }}
QMenu {{ background:{menu}; border:1px solid {border}; }} QMenu::item {{ padding:4px 22px; }}
QMenu::item:selected {{ background:{accent}; color:{on_accent}; }} QMenu::separator {{ height:1px; background:{border}; margin:3px 6px; }}
QToolTip {{ background:{menu}; color:{text}; border:1px solid {border}; padding:2px 4px; }}
QScrollBar:vertical {{ background:{panel}; width:10px; margin:0; }}
QScrollBar:horizontal {{ background:{panel}; height:10px; margin:0; }}
QScrollBar::handle:vertical {{ background:{border}; min-height:28px; border-radius:4px; margin:1px; }}
QScrollBar::handle:horizontal {{ background:{border}; min-width:28px; border-radius:4px; margin:1px; }}
QScrollBar::handle:vertical:hover, QScrollBar::handle:horizontal:hover {{ background:{accent}; }}
QScrollBar::add-line, QScrollBar::sub-line {{ width:0; height:0; }}
QScrollBar::add-page, QScrollBar::sub-page {{ background:none; }}
""".format(**t)


QSS = make_qss(DEFAULT_THEME)


def fmt(t):
    t = int(max(0, t or 0))
    return f"{t // 3600:02d}:{t // 60 % 60:02d}:{t % 60:02d}"


# --------------------------------------------------------------------------- video widget
class ClickSlider(QSlider):
    """Horizontal slider: click/drag anywhere jumps there; emits a 0..1 fraction."""
    fraction = Signal(float)

    def __init__(self, maximum=1000):
        super().__init__(Qt.Horizontal)
        self.setRange(0, maximum)
        self.setFocusPolicy(Qt.NoFocus)
        self.setMouseTracking(True)

    def _frac(self, e):
        return min(1.0, max(0.0, e.position().x() / max(1, self.width())))

    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton:
            f = self._frac(e)
            self.setValue(round(f * self.maximum()))
            self.setSliderDown(True)
            self.fraction.emit(f)
            e.accept()

    def mouseMoveEvent(self, e):
        f = self._frac(e)
        if self.isSliderDown():
            self.setValue(round(f * self.maximum()))
            self.fraction.emit(f)
        t = getattr(self, "tip_fn", None)
        if t:
            QToolTip.showText(e.globalPosition().toPoint(), t(f), self)

    def mouseReleaseEvent(self, e):
        if e.button() == Qt.LeftButton:
            self.setSliderDown(False)


# --------------------------------------------------------------------------- main window
class Player(QWidget):
    """Main window. Everything user-facing is driven by `cfg` (JSON) and the active skin."""

    def __init__(self, cfg, skin_name=None, renderer=None):
        super().__init__()
        self.cfg = cfg
        self.setAcceptDrops(True)
        self.setWindowFlag(Qt.FramelessWindowHint, True)   # always frameless: every skin draws its own frame
        self.settings = QSettings(cfg.app_id, cfg.app_id)
        self.items, self.index = [], -1
        self.pos = self.dur = 0.0
        self.shuffle, self.repeat = False, "off"      # repeat: off | one | all
        self.fullscreen = self.slim = self.auto_slimmed = False
        self._normal_geo = None
        self._eof = False
        self._ab_saved = None
        self._shortcuts = []
        self.mouse_map = {}
        self.st = SimpleNamespace(
            pos=0.0, dur=0.0, volume=80.0, speed=1.0, mute=False, paused=True, toggles={},
            vcodec="", acodec="", channels=0, vbr=0, abr=0, ab_a=None, ab_b=None, filetype="")
        self.skin = None
        self.theme = dict(DEFAULT_THEME)
        self.chrome = []
        self._accent_cfg = None
        self.audio = None                         # AudioSkinWindow while a compact audio skin is active
        self.keys_host = self                     # widget the hotkey shortcuts live on (the visible window)

        self.view = make_view(renderer)
        self.mpv = self.view.mpv
        v = self.view
        v.prop.connect(self.on_prop)
        v.clicked.connect(self._on_click)
        v.double_clicked.connect(self._on_double)
        v.gesture.connect(self.on_gesture)
        v.context.connect(self._on_right)
        v.moved.connect(self.on_mouse_move)
        self._click_timer = QTimer(self, singleShot=True)
        self._click_timer.timeout.connect(lambda: self.on_gesture("click"))
        self._idle = QTimer(self, singleShot=True, interval=2000)
        self._idle.timeout.connect(self.hide_idle)

        self.list = QListWidget()
        self.list.setFocusPolicy(Qt.NoFocus)
        self.list.itemDoubleClicked.connect(lambda it: self.play_index(self.list.row(it)))
        self.playlist_panel = self.list
        self.playlist_panel.setMinimumWidth(240)
        self.playlist_panel.hide()
        self.stage = QWidget()   # picture + playlist; hidden as one unit in slim mode
        row = QHBoxLayout(self.stage); row.setContentsMargins(0, 0, 0, 0); row.setSpacing(0)
        row.addWidget(self.view, 1); row.addWidget(self.playlist_panel)

        self.root = QVBoxLayout(self); self.root.setContentsMargins(0, 0, 0, 0); self.root.setSpacing(0)
        self.mid = QHBoxLayout(); self.mid.setSpacing(0)
        self.controls_layout = QVBoxLayout(); self.controls_layout.setSpacing(0)
        self.controls_layout.addWidget(self.stage, 1)
        self.setStyleSheet(make_qss(self.theme))
        win = cfg.settings.get("window", {})
        self.resize(int(win.get("width", 1059)), int(win.get("height", 642)))
        if win.get("remember_geometry", True) and self.settings.value("geometry"):
            self.restoreGeometry(self.settings.value("geometry"))
        self.plist_tab = dsfskin.PlaylistTab(self, self.view)   # hover-revealed toggle on the picture's right edge
        self.view.installEventFilter(self)

        self.bookmarks = json.loads(self.settings.value("bookmarks", "{}"))
        pb = cfg.settings.get("playback", {})
        self.mpv.volume = float(self.settings.value("volume", cfg.settings.get("audio", {}).get("volume", 55)))
        try:
            self.mpv.hwdec = pb.get("hwdec", "auto-safe")
        except Exception:
            pass
        if cfg.settings.get("playlist", {}).get("visible_at_start"):
            self.playlist_panel.show()
        if win.get("always_on_top"):
            QTimer.singleShot(0, self.a_toggle_on_top)
        self.apply_branding()
        self.rebind()
        # initial skin: CLI/arg > saved choice > branding default > any bundled skin > plain Qt
        want = skin_name or self.settings.value("skin")
        fallback = cfg.branding.get("default_skin")
        self._first_chrome = True
        # the branding default skin is optional artwork the user may not have: use the built-in look without a complaint
        self.set_skin_by_name(want or fallback or "default", remember=False, first=True, quiet=not want)

    # ---- branding, skins -----------------------------------------------------
    def apply_branding(self):
        ico = self.cfg.icon_path("app")
        if ico:
            icon = QIcon(ico)
            self.setWindowIcon(icon)
            QApplication.instance().setWindowIcon(icon)
        QApplication.instance().setApplicationName(self.cfg.app_name)
        self.setWindowTitle(self.cfg.app_name)

    BUILTIN_SKIN = defaultskin.NAME

    def accent(self):
        """Accent colour for the default look: Preferences > Appearance, else branding.json "accent", else violet."""
        return self.settings.value("accent") or self.cfg.branding.get("accent") or defaultskin.DEFAULT_ACCENT

    def set_accent(self, color):
        """Change the accent live: re-draws the built-in skin and re-colours the plain (Default Qt) theme."""
        self.settings.setValue("accent", color)
        cur = self.skin.name if self.skin else None
        if cur == self.BUILTIN_SKIN:
            self.set_skin_by_name(self.BUILTIN_SKIN, remember=False)
        else:
            self.apply_theme(self.skin)
            if self.skin is None:                      # plain controls own their icons: rebuild them with the new colours
                self._install_chrome(None)

    def _builtin_skin_path(self):
        d = Path(self.cfg.dir) / "cache"
        d.mkdir(parents=True, exist_ok=True)
        path = d / f"{self.BUILTIN_SKIN}.dsf"
        path.write_bytes(defaultskin.build(self.accent()))
        return path

    def discover_skins(self):
        found = {self.BUILTIN_SKIN: Path(self.cfg.dir) / "cache" / f"{self.BUILTIN_SKIN}.dsf",       # generated when selected
                 potluckaudio.NAME: Path(potluckaudio.NAME),                                            # built-in compact audio skin
                 potluckaudio.BAR_NAME: Path(potluckaudio.BAR_NAME)}                                    # built-in slim JetAudio-style bar
        for d in cfgmod.skin_dirs(self.cfg.dir):
            if d.is_dir():
                for f in sorted(p for p in d.iterdir() if p.suffix.lower() in (".dsf", ".jsk", ".wsz", ".vlt")):
                    found.setdefault(f.stem, f)
        extra = ENV("SKIN")
        if extra and extra.lower() != "none" and Path(extra).is_file():
            found.setdefault(Path(extra).stem, Path(extra))
        return found

    def set_skin_by_name(self, name, remember=True, first=False, quiet=False):
        if self.fullscreen:
            return False
        sk = None
        audio = self._audio_skin_for(name)
        if audio is False:                                  # recognised audio-skin file that cannot be loaded: keep what we have
            return False
        if audio is not None:
            self._enter_audio(audio)
            if remember:
                self.settings.setValue("skin", name)
            return True
        if name and name.lower() not in ("default", "none", "default (qt)"):
            if name.lower() == self.BUILTIN_SKIN.lower():
                path = self._builtin_skin_path()
            else:
                path = self.discover_skins().get(name) or (Path(name) if Path(name).is_file() else None)
            if path is None:
                if not quiet:
                    self.report(f"Skin '{name}' not found")
            else:
                try:
                    sk = dsfskin.Skin(path)
                except Exception as e:
                    self.report(f"Could not load skin '{name}': {e}")
        self._leave_audio()
        self._install_chrome(sk)
        if remember:
            self.settings.setValue("skin", sk.name if sk else "default")
        return True

    # ---- compact audio skins (JetAudio .jsk, Winamp .wsz, built-in Potluck Audio)
    def _audio_skin_for(self, name):
        """AudioSkin for `name` if it names an audio skin, else None. A load failure is reported and returns None."""
        if not name:
            return None
        if name.lower() == potluckaudio.NAME.lower():
            return potluckaudio.build(self.accent())
        if name.lower() == potluckaudio.BAR_NAME.lower():
            return potluckaudio.build_bar(self.accent())
        path = self.discover_skins().get(name) or (Path(name) if Path(name).is_file() else None)
        if path is None or Path(path).suffix.lower() not in (".jsk", ".wsz", ".vlt"):
            return None
        try:
            return skinformats.load(path)
        except Exception as e:
            self.report(f"Could not load skin '{name}': {e}")
            return False

    def _enter_audio(self, model):
        self._leave_audio()
        aw = AudioSkinWindow(self, model)
        aw.move(self.frameGeometry().topLeft())
        self.audio, self.keys_host = aw, aw
        self.rebind()
        aw.show()
        self.hide()

    def _leave_audio(self):
        if self.audio is None:
            return
        aw, self.audio = self.audio, None
        aw.replacing = True
        aw.close(); aw.deleteLater()
        self.keys_host = self
        self.rebind()
        self.show()

    def a_show_main_window(self):
        self.setVisible(not self.isVisible())

    def report(self, msg):
        print(f"[{APP}] {msg}", file=sys.stderr)
        if hasattr(self, "controls"):
            self.osd(msg)

    def _install_chrome(self, sk):
        """Create title bar / borders / control bar for `sk` (None = plain Qt) and swap them in live."""
        old = [getattr(self, n, None) for n in ("titlebar", "bl", "br", "bb", "controls")]
        if sk:
            controls = dsfskin.AdvBar(sk, self)
            title = dsfskin.TitleBar(sk, self)
        else:
            controls = self._build_controls()
            title = dsfskin.PlainTitleBar(self)
        bl, br, bb = (dsfskin.Border(sk, k) for k in ("left", "right", "bottom"))
        new = [title, bl, br, bb, controls]
        self.skin = sk
        self.apply_theme(sk)
        if old[0] is None:                               # first build
            self.root.addWidget(title)
            self.mid.addWidget(bl); self.mid.addLayout(self.controls_layout, 1); self.mid.addWidget(br)
            self.root.addLayout(self.mid, 1)
            self.root.addWidget(bb)
            self.controls_layout.addWidget(controls)
        else:
            self.root.replaceWidget(old[0], title)
            self.mid.replaceWidget(old[1], bl); self.mid.replaceWidget(old[2], br)
            self.root.replaceWidget(old[3], bb)
            self.controls_layout.replaceWidget(old[4], controls)
            for w in old:
                w.hide(); w.deleteLater()
        self.titlebar, self.bl, self.br, self.bb, self.controls = new
        self.chrome = [self.titlebar, self.bl, self.br, self.bb]
        self.setMinimumSize(*((460, 320) if sk else (420, 240)))
        if self.slim:
            self.setMinimumHeight(0)
        self.titlebar.title = self.windowTitle()
        if not sk:
            self.seek.tip_fn = lambda f: fmt(f * self.dur)
            self._sync_plain()
        for w in new:
            w.show()
        self.plist_tab.set_tip()
        self.update()

    def _sync_plain(self):
        st = self.st
        self.update_time()
        self.b_play.setIcon(self._icon(QStyle.SP_MediaPlay if st.paused else QStyle.SP_MediaPause))
        self.vol.blockSignals(True); self.vol.setValue(int(st.volume)); self.vol.blockSignals(False)
        self.b_mute.setIcon(self._icon(QStyle.SP_MediaVolumeMuted if st.mute else QStyle.SP_MediaVolume))
        self.speed_lbl.setText(f"{st.speed:.2f}x".replace(".00x", ".0x"))

    def a_skin_next(self):
        names = ["default"] + list(self.discover_skins())
        cur = self.skin.name if self.skin else "default"
        self.a_skin_set(names[(names.index(cur) + 1) % len(names)] if cur in names else names[0])

    def a_skin_set(self, name):
        if self.set_skin_by_name(name):
            self.osd("Skin: " + (self.skin.name if self.skin else "Default (Qt)"))

    # ---- bindings -------------------------------------------------------------
    def rebind(self):
        for sc in self._shortcuts:
            sc.setEnabled(False); sc.setParent(None); sc.deleteLater()
        self._shortcuts = []
        seen = {}
        for b in self.cfg.hotkeys:
            for k in b["keys"]:
                ks = QKeySequence(k)
                if ks.isEmpty():
                    self.cfg.errors.append(f"hotkeys: cannot parse key '{k}' for {b['action']}")
                    continue
                ident = ks.toString()
                if ident in seen:
                    self.cfg.errors.append(f"hotkeys: '{k}' is bound to both {seen[ident]} and {b['action']}")
                seen[ident] = b["action"]
                sc = QShortcut(ks, self.keys_host)
                sc.setContext(Qt.ApplicationShortcut)
                sc.activated.connect(lambda a=b["action"], g=list(b.get("args", [])): self.run(a, g))
                self._shortcuts.append(sc)
        self.mouse_map = {m["gesture"].lower(): (m["action"], list(m.get("args", []))) for m in self.cfg.mouse}
        for e in self.cfg.errors:
            print(f"[{APP}] config: {e}", file=sys.stderr)

    def run(self, action, args=(), _depth=0):
        """Run a registry action (or a user macro) by id."""
        steps = actions.macro(action)
        if steps is not None:
            if _depth > 5:
                return
            for st in steps:
                self.run(st.get("action", ""), st.get("args", []), _depth + 1)
            return
        fn = getattr(self, "a_" + action, None)
        if fn is None:
            self.report(f"Action '{action}' is not available")
            return
        try:
            fn(*args)
        except Exception as e:  # a bad binding must never take the player down
            self.report(f"{action} failed: {e}")

    def on_gesture(self, name):
        hit = self.mouse_map.get(name.lower())
        if hit:
            self.run(hit[0], hit[1])

    def _on_click(self):
        if "double" in self.mouse_map:
            self._click_timer.start(QApplication.doubleClickInterval())
        else:
            self.on_gesture("click")

    def _on_double(self):
        self._click_timer.stop()
        self.on_gesture("double")

    def _on_right(self, gpos):
        if "right" in self.mouse_map:
            self.on_gesture("right")
        else:
            self.context_menu(gpos)

    def a_reload_config(self):
        self.cfg.reload()
        self.apply_branding()
        self.rebind()
        n = len(self.cfg.errors)
        self.osd("Config reloaded" + (f" ({n} problem(s), see terminal)" if n else ""))

    # ---- UI
    # QStyle standard-pixmap -> name in icons.py (the built-in vector set); anything else falls back to the Qt style
    _ICON_NAME = {QStyle.SP_MediaPlay: "play", QStyle.SP_MediaPause: "pause", QStyle.SP_MediaStop: "stop",
                  QStyle.SP_MediaSkipBackward: "prev", QStyle.SP_MediaSkipForward: "next", QStyle.SP_DirOpenIcon: "open",
                  QStyle.SP_MediaVolume: "volume", QStyle.SP_MediaVolumeMuted: "mute",
                  QStyle.SP_TitleBarMaxButton: "fullscreen", QStyle.SP_FileDialogDetailedView: "playlist",
                  QStyle.SP_TitleBarShadeButton: "slim"}

    def _icon(self, sp):
        name = self._ICON_NAME.get(sp)
        if name is None:
            return self.style().standardIcon(sp)
        user = self.cfg.ui_icon_path(name)                  # branding.json  icons.ui.<name>  wins
        return QIcon(user) if user else icons.make(name, self.theme["text"])

    def _btn(self, sp, tip, fn):
        b = QPushButton()
        b.setIcon(self._icon(sp)); b.setToolTip(tip); b.setFocusPolicy(Qt.NoFocus)
        b.clicked.connect(fn)
        return b

    def _build_controls(self):
        w = QWidget()
        col = QVBoxLayout(w); col.setContentsMargins(8, 4, 8, 6); col.setSpacing(2)
        self.seek = ClickSlider(1000)
        self.seek.fraction.connect(self.seek_fraction)
        col.addWidget(self.seek)
        row = QHBoxLayout(); row.setSpacing(2)
        self.b_play = self._btn(QStyle.SP_MediaPlay, "Play/Pause (Space)", lambda: self.do("toggle_pause"))
        row.addWidget(self.b_play)
        row.addWidget(self._btn(QStyle.SP_MediaStop, "Stop", lambda: self.do("stop")))
        row.addWidget(self._btn(QStyle.SP_MediaSkipBackward, "Previous (PgUp)", lambda: self.do("prev")))
        row.addWidget(self._btn(QStyle.SP_MediaSkipForward, "Next (PgDn)", lambda: self.do("next")))
        row.addWidget(self._btn(QStyle.SP_DirOpenIcon, "Open file(s) (F3)", lambda: self.do("open_files")))
        self.time = QLabel("00:00:00 / 00:00:00"); self.time.setObjectName("time")
        row.addSpacing(8); row.addWidget(self.time); row.addStretch(1)
        self.speed_lbl = QLabel("1.0x"); row.addWidget(self.speed_lbl)
        self.b_mute = self._btn(QStyle.SP_MediaVolume, "Mute (M)", lambda: self.do("toggle_mute"))
        row.addWidget(self.b_mute)
        self.vol = ClickSlider(130); self.vol.setFixedWidth(90)
        self.vol.fraction.connect(lambda f: setattr(self.mpv, "volume", round(f * 130)))
        row.addWidget(self.vol)
        row.addWidget(self._btn(QStyle.SP_TitleBarMaxButton, "Fullscreen (Enter)", lambda: self.do("toggle_fullscreen")))
        row.addWidget(self._btn(QStyle.SP_FileDialogDetailedView, "Playlist (F6)", lambda: self.do("toggle_playlist")))
        row.addWidget(self._btn(QStyle.SP_TitleBarShadeButton, "Slim mode (Ctrl+Alt+M)", lambda: self.do("toggle_slim")))
        col.addLayout(row)
        return w

    # ---- command dispatcher (keys, mouse, buttons, menu all go through here)
    def do(self, action):
        """Internal helper: str id, or (id, arg) tuple (used by the skin bar)."""
        if isinstance(action, tuple):
            self.run(action[0], [action[1]])
        elif action == "context_menu":
            self.context_menu(self.cursor().pos())
        else:
            self.run(action, [])

    def osd(self, text):
        try:
            self.mpv.command("show-text", text, 1200)
        except Exception:
            pass

    def a_toggle_pause(self):
        if self.index < 0 and self.items:
            self.play_index(0)
        else:
            self.mpv.pause = not self.mpv.pause

    def a_stop(self):
        self.mpv.command("stop"); self.pos = self.dur = 0; self.update_time()

    def a_seek(self, d):
        self.mpv.command("seek", d, "relative")

    def a_volume(self, d):
        v = max(0, min(130, (self.mpv.volume or 0) + d))
        self.mpv.volume = v; self.osd(f"Volume {int(v)}%")

    # ---- delete the current / last played file (Delete = trash, Shift+Delete = permanent)
    def _file_to_delete(self):
        path = self.items[self.index] if 0 <= self.index < len(self.items) else self.settings.value("last_file", "")
        return path if path and "://" not in path and os.path.isfile(path) else None

    def _after_delete(self, path):
        gone = path in self.items
        if gone:
            i = self.items.index(path)
            self.items.pop(i); self.list.takeItem(i)
            if i == self.index:
                self.mpv.command("stop"); self.index = -1
                if self.items:
                    self.play_index(min(i, len(self.items) - 1))
            elif i < self.index:
                self.index -= 1
        self.settings.remove("last_file")

    def a_delete_file(self):
        path = self._file_to_delete()
        if not path:
            return self.osd("Nothing to delete")
        if QMessageBox.question(self, "Move to trash", f"Move this file to the trash?\n\n{path}") != QMessageBox.Yes:
            return
        from PySide6.QtCore import QFile
        self._release(path)
        if QFile.moveToTrash(path):
            self._after_delete(path); self.osd("Moved to trash")
        else:
            QMessageBox.warning(self, "Delete", "The file could not be moved to the trash.")

    def a_delete_file_permanent(self):
        path = self._file_to_delete()
        if not path:
            return self.osd("Nothing to delete")
        if QMessageBox.warning(self, "Delete permanently", f"Delete this file permanently? It cannot be recovered.\n\n{path}",
                               QMessageBox.Yes | QMessageBox.No, QMessageBox.No) != QMessageBox.Yes:
            return
        self._release(path)
        try:
            os.remove(path); self._after_delete(path); self.osd("Deleted")
        except OSError as e:
            QMessageBox.warning(self, "Delete", f"Could not delete the file: {e}")

    def _release(self, path):
        """Let go of the file before deleting it (Windows keeps playing files locked)."""
        if 0 <= self.index < len(self.items) and self.items[self.index] == path:
            self.save_position(); self.mpv.command("stop")

    def a_toggle_mute(self):
        self.mpv.mute = not self.mpv.mute

    def a_speed(self, d):
        s = round(max(0.1, min(8.0, (self.mpv.speed or 1.0) + d)), 2)
        self.mpv.speed = s; self.osd(f"Speed {s}x")

    def a_speed_reset(self):
        self.mpv.speed = 1.0; self.osd("Speed 1.0x")

    def a_speed_toggle(self):
        """Z: back to 1x, and again to the speed you had before."""
        cur = float(self.mpv.speed or 1.0)
        if abs(cur - 1.0) > 1e-6:
            self._speed_before = cur
            self.mpv.speed = 1.0; self.osd("Speed 1.0x")
        elif getattr(self, "_speed_before", None):
            self.mpv.speed = self._speed_before; self.osd(f"Speed {self._speed_before}x")
        else:
            self.osd("Speed 1.0x")

    def a_frame_forward(self):
        self.mpv.command("frame-step")

    def a_frame_back(self):
        self.mpv.command("frame-back-step")

    def a_screenshot(self):
        self.mpv.command("screenshot"); self.osd("Screenshot saved to ~/Pictures/potluck_player")

    def a_prev(self):
        if self.items:
            self.play_index(max(0, self.index - 1))

    def a_next(self, auto=False):
        if not self.items:
            return
        if auto and self.repeat == "one":
            return self.play_index(self.index)
        i = random.randrange(len(self.items)) if self.shuffle else self.index + 1
        if i >= len(self.items):
            if self.repeat == "all":
                i = 0
            else:
                return
        self.play_index(i)

    def a_open_files(self):
        exts = " ".join("*" + e for e in sorted(MEDIA_EXT))
        files, _ = QFileDialog.getOpenFileNames(self, "Open", str(Path.home()), f"Media ({exts});;All files (*)")
        if files:
            self.add_paths(files)

    def a_open_folder(self):
        d = QFileDialog.getExistingDirectory(self, "Open folder", str(Path.home()))
        if d:
            self.add_paths([d])

    def a_open_url(self):
        url, ok = QInputDialog.getText(self, "Open URL", "URL:")
        if ok and url.strip():
            self.add_paths([url.strip()])

    def a_open_sub(self):
        f, _ = QFileDialog.getOpenFileName(self, "Subtitle", str(Path.home()), SUB_EXT)
        if f:
            self.mpv.command("sub-add", f, "select")

    def a_toggle_playlist(self):
        self.playlist_panel.setVisible(not self.playlist_panel.isVisible())
        self.plist_tab.set_tip(); self.plist_tab.update()
        QTimer.singleShot(0, self.place_plist_tab)

    def place_plist_tab(self):
        t = self.plist_tab
        t.move(self.view.width() - t.width(), (self.view.height() - t.height()) // 2)
        t.raise_(); t.update()

    def eventFilter(self, obj, ev):
        if obj is self.view and ev.type() == QEvent.Resize:
            self.place_plist_tab()
        return super().eventFilter(obj, ev)

    def apply_theme(self, sk):
        """Qt popups (playlist, dialogs, menus) take their colours from the skin, or the built-in palette without one."""
        try:
            self.theme = sk.theme() if sk else themed(self.accent())
        except Exception as e:                      # an odd skin must never break startup
            self.report(f"Could not derive colours from the skin: {e}")
            self.theme = themed(self.accent())
        self.setStyleSheet(make_qss(self.theme))
        self.plist_tab.update()

    def a_toggle_on_top(self):
        self.setWindowFlag(Qt.WindowStaysOnTopHint, not bool(self.windowFlags() & Qt.WindowStaysOnTopHint))
        self.show()

    def a_quit(self):
        self.close()

    # fullscreen: controls float over the video so the picture never resizes
    def a_toggle_fullscreen(self):
        self.leave_fs() if self.fullscreen else self.enter_fs()

    def a_leave_fullscreen(self):
        if self.fullscreen:
            self.leave_fs()

    def enter_fs(self):
        if self.slim:
            self.a_toggle_slim()
        self.fullscreen = True
        for w in self.chrome:
            w.hide()
        self.controls_layout.removeWidget(self.controls)
        self.controls.setParent(self.view)
        self.playlist_panel.hide()
        self.showFullScreen()
        self.place_overlay(); self.controls.hide(); self._idle.start()

    def leave_fs(self):
        self.fullscreen = False
        self.view.setCursor(Qt.ArrowCursor)
        self.controls.setParent(self)
        self.controls_layout.addWidget(self.controls)
        self.controls.show()
        for w in self.chrome:
            w.show()
        self.showNormal()

    def place_overlay(self):
        h = self.controls.height() if self.skin else self.controls.sizeHint().height()
        self.controls.setGeometry(0, self.view.height() - h, self.view.width(), h)
        self.controls.raise_()

    def resizeEvent(self, e):
        super().resizeEvent(e)
        if self.fullscreen:
            self.place_overlay()

    def on_mouse_move(self, x, y):
        self.view.setCursor(Qt.ArrowCursor)
        if self.fullscreen:
            if y > self.view.height() * 0.85:
                self.place_overlay(); self.controls.show()
            self._idle.start()

    def hide_idle(self):
        if self.fullscreen:
            if not self.controls.underMouse():
                self.controls.hide()
                self.view.setCursor(Qt.BlankCursor)
            else:
                self._idle.start()


    # JetAudio-Slimbar-like compact mode: hides picture + playlist
    def a_toggle_slim(self):
        if self.fullscreen:
            return
        if not self.slim:
            self._normal_geo = self.saveGeometry()
            self.slim = True
            self.stage.hide(); self.playlist_panel.hide()
            self.setFixedHeight(sum(w.height() for w in self.chrome[:1] + self.chrome[3:]) + self.controls.height()
                                if self.skin else self.controls.sizeHint().height())
            self.resize(680, self.height())
        else:
            self.slim = False
            self.setMinimumHeight(0); self.setMaximumHeight(16777215)
            self.stage.show()
            if self._normal_geo:
                self.restoreGeometry(self._normal_geo)
        self.auto_slimmed = False

    # ---- playlist
    def open_paths(self, paths, enqueue=False):
        """Open from the command line / another instance: replace the playlist, or enqueue."""
        if not enqueue:
            self.items.clear(); self.list.clear(); self.index = -1
        self.add_paths(paths, play=not enqueue or self.index < 0)

    def add_paths(self, paths, play=True):
        new = []
        for p in paths:
            ext = os.path.splitext(p)[1].lstrip(".").lower()
            if "://" not in p and ext in playlists.EXTS and os.path.isfile(p):       # M3U/M3U8/PLS/XSPF/WAX/ASX/DPL
                new += [x for x in playlists.parse(p) if "://" in x or os.path.exists(x)]
                continue
            if "://" not in p and ext in SUBTITLE_EXT and os.path.isfile(p):         # a subtitle file: attach to what is playing
                try:
                    self.mpv.command("sub-add", os.path.abspath(p), "select"); self.osd("Subtitle loaded")
                except Exception:
                    pass
                continue
            if "://" in p:
                new.append(p)
            elif os.path.isdir(p):
                new += sorted(str(f) for f in Path(p).rglob("*") if f.suffix.lower() in MEDIA_EXT)
            elif os.path.exists(p):
                new.append(os.path.abspath(p))
        start = len(self.items)
        for p in new:
            self.items.append(p)
            self.list.addItem(os.path.basename(p) or p)
        if new and play:
            self.play_index(start)

    def _remember_recent(self, path):
        pb = self.cfg.settings.get("playback", {})
        if not pb.get("history", True):
            return
        rec = [p for p in json.loads(self.settings.value("recent", "[]")) if p != path]
        self.settings.setValue("recent", json.dumps(([path] + rec)[: int(pb.get("history_size", 20))]))

    def save_position(self):
        if self.index < 0 or not self.cfg.settings.get("playback", {}).get("resume", True):
            return
        try:
            self.mpv.command("delete-watch-later-config" if self._eof else "write-watch-later-config")
        except Exception:
            pass

    def play_index(self, i):
        if not 0 <= i < len(self.items):
            return
        self.save_position()
        self._eof = False
        ext = os.path.splitext(self.items[i])[1].lstrip(".").lower()
        self.st.filetype = dsfskin.EXT_TYPE.get(ext, "etc")
        self.index = i
        self.list.setCurrentRow(i)
        if "://" not in self.items[i]:
            self.settings.setValue("last_file", self.items[i])
        self._remember_recent(self.items[i])
        self.mpv.pause = False          # set BEFORE loading: a sync property call right after
        self.mpv.play(self.items[i])    # loadfile can stall the UI thread while mpv opens the VO

    # ---- mpv -> UI
    def on_prop(self, name, v):
        st = self.st
        if name == "time-pos":
            self.pos = st.pos = v or 0.0
        elif name == "duration":
            self.dur = st.dur = v or 0.0
        elif name == "pause":
            st.paused = bool(v)
        elif name == "volume" and v is not None:
            st.volume = float(v)
        elif name == "mute":
            st.mute = bool(v)
        elif name == "speed" and v:
            st.speed = float(v)
        elif name == "video-bitrate":
            st.vbr = v or 0
        elif name == "audio-bitrate":
            st.abr = v or 0
        elif name == "ab-loop-a":
            st.ab_a = v if isinstance(v, (int, float)) else None
        elif name == "ab-loop-b":
            st.ab_b = v if isinstance(v, (int, float)) else None
        elif name == "eof-reached":
            self._eof = bool(v)
            if v:
                self.a_next(auto=True)
        elif name == "media-title" and v:
            self.setWindowTitle(self.cfg.title_for(v))
            if getattr(self, "titlebar", None) is not None:      # no chrome yet while an audio skin is the startup skin
                self.titlebar.title = v; self.titlebar.update()
        elif name == "track-list" and v:
            for t in v:
                if t.get("type") == "video" and t.get("selected") and not t.get("albumart"):
                    st.vcodec = t.get("codec", "")
                elif t.get("type") == "audio" and t.get("selected"):
                    st.acodec = t.get("codec", ""); st.channels = t.get("demux-channel-count") or 0
            self.auto_slim(v)
        if self.skin:
            self.controls.update()
            return
        if name in ("time-pos", "duration"):
            self.update_time()
        elif name == "pause":
            if hasattr(self, "b_play"):
                self.b_play.setIcon(self._icon(QStyle.SP_MediaPlay if v else QStyle.SP_MediaPause))
        elif name == "volume" and v is not None:
            if hasattr(self, "vol"):                 # plain controls exist only in the Default (Qt) look
                self.vol.blockSignals(True); self.vol.setValue(int(v)); self.vol.blockSignals(False)
        elif name == "mute":
            if hasattr(self, "b_mute"):
                self.b_mute.setIcon(self._icon(QStyle.SP_MediaVolumeMuted if v else QStyle.SP_MediaVolume))
        elif name == "speed" and v:
            if hasattr(self, "speed_lbl"):
                self.speed_lbl.setText(f"{v:.2f}x".replace(".00x", ".0x"))
        elif name == "media-title" and v:
            pass

    def update_time(self):
        if self.skin or not hasattr(self, "time"):      # skinned looks and audio skins draw their own time
            return
        self.time.setText(f"{fmt(self.pos)} / {fmt(self.dur)}")
        if self.dur and not self.seek.isSliderDown():
            self.seek.blockSignals(True)
            self.seek.setValue(int(self.pos / self.dur * self.seek.maximum()))
            self.seek.blockSignals(False)

    def a_seek_fraction(self, f):
        if self.dur:
            self.mpv.command("seek", f * self.dur, "absolute")

    seek_fraction = a_seek_fraction

    def auto_slim(self, tracks):
        has_video = any(t.get("type") == "video" and not t.get("albumart") for t in tracks)
        if not has_video and not self.slim and not self.fullscreen:
            self.a_toggle_slim(); self.auto_slimmed = True
        elif has_video and self.slim and self.auto_slimmed:
            self.a_toggle_slim()

    # ---- AdvCtrl-bar actions
    def a_set_volume(self, v):
        self.mpv.volume = max(0, min(130, v)); self.osd(f"Volume {int(v)}%")

    def a_set_speed(self, v):
        v = round(v, 2); self.mpv.speed = v; self.osd(f"Speed {v}x")

    def a_cycle_page(self):
        if self.skin:
            self.controls.page = (self.controls.page + 1) % 4; self.controls.update()

    def a_ab_start(self):
        self.mpv.ab_loop_a = self.st.pos; self.osd(f"A-B start {fmt(self.st.pos)}")

    def a_ab_end(self):
        self.mpv.ab_loop_b = self.st.pos; self.osd(f"A-B end {fmt(self.st.pos)}")

    def a_ab_reset(self):
        self.mpv.ab_loop_a = "no"; self.mpv.ab_loop_b = "no"; self.osd("A-B repeat off")

    def _bm_key(self):
        return self.items[self.index] if 0 <= self.index < len(self.items) else ""

    def _bm_save(self):
        self.settings.setValue("bookmarks", json.dumps(self.bookmarks))

    def a_bookmark_add(self):
        k = self._bm_key()
        if k:
            self.bookmarks.setdefault(k, []).append(round(self.st.pos, 2))
            self.bookmarks[k] = sorted(set(self.bookmarks[k])); self._bm_save()
            self.osd(f"Bookmark {fmt(self.st.pos)} added")

    def _bm_jump(self, step):
        marks = self.bookmarks.get(self._bm_key(), [])
        cand = [m for m in marks if (m > self.st.pos + 0.5 if step > 0 else m < self.st.pos - 0.5)]
        if cand:
            t = min(cand) if step > 0 else max(cand)
            self.mpv.command("seek", t, "absolute"); self.osd(f"Bookmark {fmt(t)}")
        else:
            self.osd("No more bookmarks")

    def a_bookmark_next(self):
        self._bm_jump(1)

    def a_bookmark_prev(self):
        self._bm_jump(-1)

    def a_bookmark_clear(self):
        self.bookmarks.pop(self._bm_key(), None); self._bm_save(); self.osd("Bookmarks cleared")

    def a_audio_sync(self, d):
        v = 0.0 if d == 0 else round((self.mpv.audio_delay or 0) + d, 2)
        self.mpv.audio_delay = v; self.osd(f"Audio sync {v:+.2f}s")

    def a_sub_sync(self, d):
        v = 0.0 if d == 0 else round((self.mpv.sub_delay or 0) + d, 2)
        self.mpv.sub_delay = v; self.osd(f"Subtitle sync {v:+.2f}s")

    def a_toggle_subs(self):
        vis = not bool(self.mpv.sub_visibility)
        self.mpv.sub_visibility = vis; self.st.toggles["ID_CAPTION_VISIBLE"] = vis
        self.osd("Subtitles " + ("on" if vis else "off")); self.controls.update()

    def a_cycle_repeat(self):
        self.repeat = {"off": "all", "all": "one", "one": "off"}[self.repeat]
        self.st.toggles["ID_PLAYBACK_REPEAT"] = self.repeat != "off"
        self.osd(f"Repeat: {self.repeat}"); self.controls.update()

    FILTERS = {  # (button cmd, mpv filter) - same four toggles the skin shows as D S B T
        "D": ("ID_VIDEO_DENOISE_D", "@dn3d:lavfi=[hqdn3d=4:3:6:4.5]"),
        "S": ("ID_VIDEO_SHARPEN", "@sharp:lavfi=[unsharp=5:5:1.0:5:5:0.0]"),
        "B": ("ID_VIDEO_BLUR", "@blur:lavfi=[gblur=sigma=1.2]"),
        "T": ("ID_VIDEO_DENOISE_T", "@tden:lavfi=[hqdn3d=0:0:8:8]"),
    }

    def a_filter(self, key):
        cmd, flt = self.FILTERS[key]
        self.mpv.command("vf", "toggle", flt)
        self.st.toggles[cmd] = not self.st.toggles.get(cmd, False)
        self.osd(f"{cmd.split('_', 2)[-1].title()} {'on' if self.st.toggles[cmd] else 'off'}")
        self.controls.update()

    EQ_BANDS = (31, 62, 125, 250, 500, 1000, 2000, 4000, 8000, 16000)
    EQ_PRESETS = {"Flat": [0] * 10, "Bass boost": [6, 5, 4, 2, 0, 0, 0, 0, 0, 0], "Treble boost": [0, 0, 0, 0, 0, 1, 2, 4, 5, 6],
                  "Vocal": [-2, -1, 0, 2, 4, 4, 3, 1, 0, -1], "Loudness": [5, 3, 0, 0, -1, 0, 0, -1, 3, 4]}

    def _eq_gains(self):
        try:
            g = json.loads(self.settings.value("eq_gains", "null"))
        except ValueError:
            g = None
        return g if isinstance(g, list) and len(g) == 10 else [5, 4, 2, 0, 0, 0, 0, 0, 2, 3]

    def _eq_apply(self):
        """(Re)build the mpv audio filter from the saved gains; no-op while the equalizer is off."""
        try:
            self.mpv.command("af", "remove", "@eq")
        except Exception:
            pass
        if self.st.toggles.get("ID_AUDIO_EQULIZER"):
            bands = ",".join(f"equalizer=f={f}:t=o:w=1:g={g}" for f, g in zip(self.EQ_BANDS, self._eq_gains()) if g)
            if bands:
                self.mpv.command("af", "add", f"@eq:lavfi=[{bands}]")

    def a_toggle_eq(self):
        self.st.toggles["ID_AUDIO_EQULIZER"] = not self.st.toggles.get("ID_AUDIO_EQULIZER", False)
        self._eq_apply()
        self.osd("Equalizer " + ("on" if self.st.toggles["ID_AUDIO_EQULIZER"] else "off")); self.controls.update()

    def a_equalizer(self):
        """10-band equalizer window (F7). Themed like everything else; gains are remembered."""
        d = QDialog(self); d.setWindowTitle("Equalizer")
        lay = QVBoxLayout(d)
        top = QHBoxLayout(); lay.addLayout(top)
        on = QCheckBox("Enable"); on.setChecked(bool(self.st.toggles.get("ID_AUDIO_EQULIZER"))); top.addWidget(on)
        top.addStretch(1)
        presets = QComboBox(); presets.addItems(["Preset..."] + list(self.EQ_PRESETS)); top.addWidget(presets)
        row = QHBoxLayout(); lay.addLayout(row)
        sliders, gains = [], self._eq_gains()

        def push(_=None):
            self.settings.setValue("eq_gains", json.dumps([sl.value() for sl in sliders]))
            self._eq_apply()
        for f, g in zip(self.EQ_BANDS, gains):
            col = QVBoxLayout()
            sl = QSlider(Qt.Vertical); sl.setRange(-12, 12); sl.setValue(int(g)); sl.setMinimumHeight(130)
            sl.valueChanged.connect(push); sliders.append(sl)
            lab = QLabel(f"{f // 1000}k" if f >= 1000 else str(f)); lab.setAlignment(Qt.AlignCenter)
            col.addWidget(sl, 1, Qt.AlignHCenter); col.addWidget(lab); row.addLayout(col)

        def sync(checked):
            if checked != bool(self.st.toggles.get("ID_AUDIO_EQULIZER")):
                self.a_toggle_eq()
        on.toggled.connect(sync)

        def choose(i):
            if i > 0:
                for sl, g in zip(sliders, self.EQ_PRESETS[presets.itemText(i)]):
                    sl.blockSignals(True); sl.setValue(g); sl.blockSignals(False)
                push()
                presets.setCurrentIndex(0)
        presets.activated.connect(choose)
        d.show(); self._eq = d

    def a_toggle_normalize(self):
        self.mpv.command("af", "toggle", "@norm:lavfi=[dynaudnorm]")
        self.st.toggles["ID_AUDIO_NORMALIZE"] = not self.st.toggles.get("ID_AUDIO_NORMALIZE", False)
        self.osd("Normalizer " + ("on" if self.st.toggles["ID_AUDIO_NORMALIZE"] else "off")); self.controls.update()

    def a_goto(self):
        t, ok = QInputDialog.getText(self, "Go to", "Time (HH:MM:SS, MM:SS or seconds):")
        if ok and t.strip():
            try:
                secs = 0.0
                for part in t.strip().split(":"):
                    secs = secs * 60 + float(part)
                self.mpv.command("seek", secs, "absolute")
            except ValueError:
                self.osd("Bad time")

    def a_toggle_chrome(self):  # the skin's "floating window (skin on/off)" button
        if not self.skin or self.fullscreen:
            return
        if getattr(self, "titlebar", None) is None:
            return
        hide = self.titlebar.isVisible()
        for w in self.chrome + [self.controls]:
            w.setVisible(not hide)

    def a_control_box(self):
        d = QDialog(self); d.setWindowTitle("Control panel"); lay = QFormLayout(d)
        for label, prop in (("Brightness", "brightness"), ("Contrast", "contrast"), ("Saturation", "saturation"),
                            ("Gamma", "gamma"), ("Hue", "hue")):
            sl = QSlider(Qt.Horizontal); sl.setRange(-100, 100); sl.setValue(int(getattr(self.mpv, prop) or 0))
            sl.valueChanged.connect(lambda v, p=prop: setattr(self.mpv, p, v))
            lay.addRow(label, sl)
        di = QCheckBox("Deinterlace"); di.setChecked(bool(self.mpv.deinterlace))
        di.toggled.connect(lambda c: setattr(self.mpv, "deinterlace", c)); lay.addRow(di)
        rs = QPushButton("Reset")
        def reset():
            for p in ("brightness", "contrast", "saturation", "gamma", "hue"):
                setattr(self.mpv, p, 0)
            d.close()
        rs.clicked.connect(reset); lay.addRow(rs)
        cb = self.cfg.settings.get("control_box", {})
        d.resize(int(cb.get("width", 300)), int(cb.get("height", 159)))
        d.show(); self._ctl = d

    def track_menu(self, kind):
        m = QMenu(self)
        prop = "aid" if kind == "audio" else "sid"
        tracks = [t for t in (self.mpv.track_list or []) if t["type"] == kind]
        off = m.addAction("Off"); off.triggered.connect(lambda: self.mpv.command("set", prop, "no"))
        for t in tracks:
            a = m.addAction(f'{t["id"]}: {t.get("title") or t.get("lang") or "track"}')
            a.setCheckable(True); a.setChecked(bool(t.get("selected")))
            a.triggered.connect(lambda _=False, i=t["id"]: self.mpv.command("set", prop, str(i)))
        if kind == "sub":
            m.addSeparator(); m.addAction("Open subtitle...", lambda: self.do("open_sub"))
        m.exec(QCursor.pos())

    # bar/title-bar command ids -> actions. (left-click table; right-click passes the item's AltCmdID)
    CMD = {
        "CMD_MEDIA_PLAY": "toggle_pause", "CMD_MEDIA_PAUSE": "toggle_pause", "CMD_MEDIA_CLOSE": "stop",
        "ID_PROCESS_PREV": "prev", "ID_PROCESS_NEXT": "next",
        "ID_PLAYBACK_30SEC_BACK": ("seek", -30), "ID_PLAYBACK_30SEC_FORW": ("seek", 30),
        "ID_OPEN_FILE": "open_files", "ID_AUDIO_MUTE": "toggle_mute",
        "ID_PLAY_SPEED_SLOWER": ("speed", -0.1), "ID_PLAY_SPEED_NORMAL": "speed_reset",
        "ID_PLAY_SPEED_FASTER": ("speed", 0.1),
        "ID_PLAY_REPEAT_START_SET": "ab_start", "ID_PLAY_REPEAT_RESET": "ab_reset", "ID_PLAY_REPEAT_STOP_SET": "ab_end",
        "ID_PLAY_PREV_FRAME": "frame_back", "ID_PLAY_NEXT_FRAME": "frame_forward",
        "ID_AUDIO_SLOWER": ("audio_sync", -0.1), "ID_AUDIO_FASTER": ("audio_sync", 0.1), "ID_AUDIO_NORMAL": ("audio_sync", 0),
        "ID_CAPTION_SLOW_SYNC": ("sub_sync", -0.1), "ID_CAPTION_FAST_SYNC": ("sub_sync", 0.1), "ID_CAPTION_RESET_SYNC": ("sub_sync", 0),
        "ID_BOOKMARK_PREV": "bookmark_prev", "ID_BOOKMARK_NEXT": "bookmark_next", "ID_BOOKMARK_ADD": "bookmark_add",
        "ID_BOOKMARK_CLEAR": "bookmark_clear",
        "ID_CAPTION_VISIBLE": "toggle_subs", "ID_PLAYLIST_WINDOW": "toggle_playlist", "CMD_ATTACH_PLAYLIST": "toggle_playlist",
        "ID_CONTROL_BOX_WINDOW": "control_box", "CMD_LOAD_SKIN_XML": "control_box",
        "ID_VIDEO_IMAGE_CAPTURE": "screenshot", "ID_PLAYBACK_REPEAT": "cycle_repeat",
        "ID_AUDIO_EQULIZER": "toggle_eq", "ID_AUDIO_NORMALIZE": "toggle_normalize",
        "ID_VIDEO_DENOISE_D": ("filter", "D"), "ID_VIDEO_SHARPEN": ("filter", "S"),
        "ID_VIDEO_BLUR": ("filter", "B"), "ID_VIDEO_DENOISE_T": ("filter", "T"),
        "CMD_POPUPMENU_PLAY_GOTO": "goto",
        "ID_APP_EXIT": "quit", "CMD_MIN_WINDOW": "minimize", "CMD_MAX_WINDOW": "maximize", "CMD_RESTORE_WINDOW": "restore",
        "ID_SKIN_AUTO_HIDE": "toggle_chrome", "ID_ETC_NEXTONTOP": "toggle_on_top",
    }

    def a_minimize(self):
        self.showMinimized()

    def a_maximize(self):
        self.showMaximized()

    def a_restore(self):
        self.showNormal()

    def bar_command(self, cmd, item, right):
        if cmd in ("CMD_POPUP_USER_MENU", "CMD_POPUPMENU_ETC"):
            return self.context_menu(QCursor.pos())
        if cmd == "ID_AUDIO_SELECT_MENU":
            return self.track_menu("audio")
        if cmd == "ID_CAPTION_SELECT_MENU":
            return self.track_menu("sub")
        act = self.CMD.get(cmd)
        if act:
            self.do(act)

    # ---- more actions (registry ids -> a_<id>)
    def a_seek_start(self):
        self.mpv.command("seek", 0, "absolute")

    def a_close_file(self):
        self.save_position(); self._eof = True
        self.index = -1
        self.a_stop()

    def _adjust(self, prop, d, label):
        v = max(-100, min(100, int((getattr(self.mpv, prop) or 0) + d)))
        setattr(self.mpv, prop, v); self.osd(f"{label} {v}")

    def a_brightness(self, d): self._adjust("brightness", d, "Brightness")
    def a_contrast(self, d): self._adjust("contrast", d, "Contrast")
    def a_saturation(self, d): self._adjust("saturation", d, "Saturation")
    def a_colour(self, d): self._adjust("hue", d, "Hue")

    def a_image_reset(self):
        props = ("brightness", "contrast", "saturation", "gamma", "hue")
        current = {p: int(getattr(self.mpv, p) or 0) for p in props}
        saved = getattr(self, "_last_picture_adjustments", None)
        if any(current.values()):
            self._last_picture_adjustments = current
            target = {p: 0 for p in props}
            msg = "Color controls disabled"
        elif saved and any(saved.values()):
            target = saved
            self._last_picture_adjustments = None
            msg = "Color controls restored"
        else:
            target = {p: 0 for p in props}
            msg = "Picture reset"
        for p in props:
            setattr(self.mpv, p, target[p])
        self.osd(msg)

    def a_window_size(self, scale):
        """Set the window to a PotPlayer-style multiple of the video output size."""
        scale = float(scale)
        if scale == 0:
            self.setMinimumSize(0, 0)
            self.adjustSize()
            self.osd("Minimum window size")
            return
        if scale < 0:
            self.showMaximized()
            self.osd("Maximum window size")
            return
        params = getattr(self.mpv, "video_params", None) or {}
        if isinstance(params, dict):
            vw, vh = params.get("w"), params.get("h")
        else:
            vw, vh = None, None
        if not vw or not vh:
            vw, vh = self.view.width(), self.view.height()
        vw, vh = max(160, int(vw * scale)), max(90, int(vh * scale))
        extra_w = max(0, self.width() - self.view.width())
        extra_h = max(0, self.height() - self.view.height())
        self.resize(vw + extra_w, vh + extra_h)
        self.osd(f"Window size {scale:g}x")

    def a_mirror(self):
        self.mpv.command("vf", "toggle", "@mirror:hflip"); self.osd("Mirror")

    def a_flip_vertical(self):
        self.mpv.command("vf", "toggle", "@flipv:vflip"); self.osd("Flip vertical")

    _ASPECTS = ["-1", "16:9", "4:3", "21:9", "1:1"]

    def a_aspect_cycle(self):
        cur = str(self.mpv.video_aspect_override)
        i = (self._ASPECTS.index(cur) + 1) % len(self._ASPECTS) if cur in self._ASPECTS else 1
        self.mpv.command("set", "video-aspect-override", self._ASPECTS[i])
        self.osd("Aspect: " + ("default" if self._ASPECTS[i] == "-1" else self._ASPECTS[i]))

    def a_sub_menu(self): self.track_menu("sub")
    def a_audio_menu(self): self.track_menu("audio")

    def a_screenshot_clipboard(self):
        fd, path = tempfile.mkstemp(suffix=".png"); os.close(fd)
        try:
            self.mpv.command("screenshot-to-file", path, "window")
            QApplication.clipboard().setImage(QImage(path)); self.osd("Screenshot copied")
        finally:
            os.unlink(path)

    def a_ab_toggle(self):
        a, b = self.st.ab_a, self.st.ab_b
        if a is not None or b is not None:
            self._ab_saved = (a, b); self.a_ab_reset()
        elif self._ab_saved:
            na, nb = self._ab_saved
            if na is not None: self.mpv.ab_loop_a = na
            if nb is not None: self.mpv.ab_loop_b = nb
            self.osd("A-B repeat on")

    def a_shuffle_toggle(self):
        self.shuffle = not self.shuffle; self.osd("Shuffle " + ("on" if self.shuffle else "off"))

    def a_playlist_save(self):
        f, _ = QFileDialog.getSaveFileName(self, "Save playlist", str(Path.home() / "playlist.m3u8"), "Playlist (*.m3u8 *.m3u)")
        if f:
            Path(f).write_text("#EXTM3U\n" + "\n".join(self.items) + "\n", encoding="utf-8")

    def a_playlist_load(self):
        f, _ = QFileDialog.getOpenFileName(self, "Load playlist", str(Path.home()), "Playlist (*.m3u8 *.m3u)")
        if f:
            lines = [l.strip() for l in Path(f).read_text(encoding="utf-8", errors="replace").splitlines()]
            self.add_paths([l for l in lines if l and not l.startswith("#")])

    def a_bookmark_list(self):
        k = self._bm_key()
        d = QDialog(self); d.setWindowTitle("Bookmarks"); lay = QVBoxLayout(d)
        lst = QListWidget(); lay.addWidget(lst)
        def fill():
            lst.clear(); lst.addItems([fmt(t) for t in self.bookmarks.get(k, [])])
        fill()
        lst.itemDoubleClicked.connect(lambda it: self.mpv.command("seek", self.bookmarks[k][lst.row(it)], "absolute"))
        rm = QPushButton("Remove selected")
        def remove():
            r = lst.currentRow()
            if r >= 0:
                del self.bookmarks[k][r]; self._bm_save(); fill()
        rm.clicked.connect(remove); lay.addWidget(rm)
        d.resize(260, 320); d.show(); self._dlg = d

    def a_mpv(self, *args):
        if args and args[0] in actions.MPV_BLOCKED:
            self.report(f"mpv command '{args[0]}' is blocked"); return
        self.mpv.command(*args)

    def a_about(self):
        b = self.cfg.branding
        link = b.get("homepage", "")
        QMessageBox.about(self, f"About {self.cfg.app_name}",
            f"<b>{self.cfg.app_name}</b><br>{b.get('tagline', 'A skinnable media player.')}<br><br>"
            f"Author and maintainer: {b.get('author', '').replace('<', '&lt;').replace('>', '&gt;')}<br>"
            f"License: {b.get('license', '')} (free software, no warranty)<br>"
            + (f"<a href='{link}'>{link}</a><br>" if link else "") +
            "<br>Inspired by KMPlayer and Daum PotPlayer for Windows. Not affiliated with Kakao/Daum.<br>"
            f"Config folder: {self.cfg.dir}<br>Skin: {self.skin.name if self.skin else 'Default (Qt)'}")

    def a_register_defaults(self):
        QMessageBox.information(self, "Default player", associations.install(self.cfg))

    def maybe_ask_defaults(self):
        """First start only: offer to become the default player so double-click works."""
        if ENV("NO_PROMPT") or self.settings.value("defaults_asked") in ("1", 1, True, "true"):
            return
        box = QMessageBox(self)
        box.setWindowTitle(self.cfg.app_name)
        box.setText(f"Open video and audio files with {self.cfg.app_name} when you double-click them?")
        box.setInformativeText("This adds a menu entry and sets it as the default player for your user. "
                               "You can change it later in Preferences (F5).")
        yes = box.addButton("Yes, make it the default", QMessageBox.AcceptRole)
        later = box.addButton("Not now", QMessageBox.RejectRole)
        never = box.addButton("Don't ask again", QMessageBox.DestructiveRole)
        box.exec()
        clicked = box.clickedButton()
        if clicked is yes:
            self.settings.setValue("defaults_asked", "1")
            QMessageBox.information(self, self.cfg.app_name, associations.install(self.cfg))
        elif clicked is never:
            self.settings.setValue("defaults_asked", "1")

    def a_unregister_defaults(self):
        QMessageBox.information(self, "Default player", associations.unregister(self.cfg))

    def a_preferences(self):
        d = QDialog(self); d.setWindowTitle("Preferences"); d.resize(720, 520)
        tabs = QTabWidget(); lay = QVBoxLayout(d); lay.addWidget(tabs)

        # --- keyboard editor (PotPlayer: F5 > General > Keyboard)
        kb = QWidget(); kl = QVBoxLayout(kb)
        rows = sorted(self.cfg.hotkeys, key=lambda b: (b["action"], json.dumps(b.get("args", []))))
        tbl = QTableWidget(len(rows), 3); tbl.setHorizontalHeaderLabels(["Action", "Args", "Keys (separate several with  |  )"])
        for r, b in enumerate(rows):
            for c, txt in enumerate((b["action"], json.dumps(b.get("args", [])), " | ".join(b["keys"]))):
                it = QTableWidgetItem(txt)
                if c < 2:
                    it.setFlags(it.flags() & ~Qt.ItemIsEditable)
                tbl.setItem(r, c, it)
        tbl.setColumnWidth(0, 190); tbl.setColumnWidth(1, 90); tbl.horizontalHeader().setStretchLastSection(True)
        kl.addWidget(tbl)
        msg = QLabel(""); kl.addWidget(msg)
        bar = QHBoxLayout()
        def save():
            out, seen = [], {}
            for r, b in enumerate(rows):
                keys = [k.strip() for k in tbl.item(r, 2).text().split("|") if k.strip()]
                for k in keys:
                    ks = QKeySequence(k).toString()
                    if not ks:
                        msg.setText(f"Cannot parse key '{k}' ({b['action']})"); return
                    if ks in seen:
                        msg.setText(f"Conflict: '{k}' is used by {seen[ks]} and {b['action']}"); return
                    seen[ks] = b["action"]
                nb = {"action": b["action"], "keys": keys}
                if b.get("args"): nb["args"] = b["args"]
                out.append(nb)
            self.cfg.save_hotkeys(out); self.a_reload_config(); msg.setText("Saved.")
        def reset():
            (self.cfg.dir / "hotkeys.json").unlink(missing_ok=True); self.a_reload_config(); d.close()
        sv = QPushButton("Save"); sv.clicked.connect(save); rs = QPushButton("Reset to defaults"); rs.clicked.connect(reset)
        bar.addWidget(sv); bar.addWidget(rs); bar.addStretch(1); kl.addLayout(bar)
        # --- appearance: accent colour of the built-in skin and of the Default (Qt) look
        ap = QWidget(); al = QVBoxLayout(ap)
        al.addWidget(QLabel("Accent colour for the built-in skin (Potluck VFD) and the Default (Qt) look.\n"
                            "Skins from .dsf files keep their own colours."))
        swatch_row = QHBoxLayout(); al.addLayout(swatch_row)
        cur = QLabel(); cur.setMinimumWidth(110)

        def show_current():
            c = self.accent()
            cur.setText(f"Current: {c}")
            cur.setStyleSheet(f"border-left: 14px solid {c}; padding-left: 8px;")

        def pick(color):
            self.set_accent(color); show_current()
        for name, col in ACCENT_PRESETS:
            b = QPushButton(name); b.setStyleSheet(f"QPushButton {{ border-left: 12px solid {col}; padding: 6px 12px 6px 8px; }}")
            b.clicked.connect(lambda _=False, c=col: pick(c)); swatch_row.addWidget(b)
        row2 = QHBoxLayout(); al.addLayout(row2)

        def custom():
            from PySide6.QtGui import QColor
            from PySide6.QtWidgets import QColorDialog
            c = QColorDialog.getColor(QColor(self.accent()), d, "Accent colour")
            if c.isValid():
                pick(c.name())
        bc = QPushButton("Custom colour..."); bc.clicked.connect(custom); row2.addWidget(bc)
        br = QPushButton("Reset to violet"); br.clicked.connect(lambda: (self.settings.remove("accent"), pick(defaultskin.DEFAULT_ACCENT),
                                                                          self.settings.remove("accent"), show_current()))
        row2.addWidget(br); row2.addStretch(1); row2.addWidget(cur)
        al.addWidget(QLabel("The same value can be set for everyone in branding.json:  \"accent\": \"#8b5cf6\""))
        al.addStretch(1)
        show_current()
        tabs.addTab(ap, "Appearance")

        tabs.addTab(kb, "Keyboard")

        # --- skins
        sw = QWidget(); sl = QVBoxLayout(sw)
        skl = QListWidget(); sl.addWidget(skl)
        def fill_skins():
            skl.clear(); skl.addItem("default")
            skl.addItems(list(self.discover_skins()))
            cur = self.skin.name if self.skin else "default"
            for i in range(skl.count()):
                if skl.item(i).text() == cur: skl.setCurrentRow(i)
        fill_skins()
        ap = QPushButton("Apply selected skin")
        ap.clicked.connect(lambda: skl.currentItem() and self.set_skin_by_name(skl.currentItem().text()))
        def add_skin():
            f, _ = QFileDialog.getOpenFileName(
                d, "Add skin", str(Path.home()),
                "Supported skins (*.dsf *.jsk *.wsz);;PotPlayer skins (*.dsf);;JetAudio skins (*.jsk);;Winamp skins (*.wsz);;All files (*)")
            if f:
                try:
                    ext = Path(f).suffix.lower()
                    if ext == ".dsf":
                        dsfskin.Skin(f)
                    elif ext in (".jsk", ".wsz"):
                        skinformats.load(f)
                    else:
                        raise ValueError("unsupported skin format")
                except Exception as e:
                    QMessageBox.warning(d, "Skin", f"Not a usable skin: {e}"); return
                dest = self.cfg.dir / "skins"; dest.mkdir(parents=True, exist_ok=True)
                (dest / Path(f).name).write_bytes(Path(f).read_bytes()); fill_skins()
        ad = QPushButton("Add skin..."); ad.clicked.connect(add_skin)
        br = QHBoxLayout(); br.addWidget(ap); br.addWidget(ad); br.addStretch(1); sl.addLayout(br)
        tabs.addTab(sw, "Skins")

        # --- associations / paths
        aw = QWidget(); al = QVBoxLayout(aw)
        al.addWidget(QLabel("Extensions: " + ", ".join(associations.enabled_exts(self.cfg))))
        b1 = QPushButton("Register as default player"); b1.clicked.connect(self.a_register_defaults)
        b2 = QPushButton("Remove registration"); b2.clicked.connect(self.a_unregister_defaults)
        al.addWidget(b1); al.addWidget(b2); al.addWidget(QLabel(f"Config folder: {self.cfg.dir}"))
        al.addWidget(QLabel("Edit branding.json, hotkeys.json, mouse.json, associations.json there, then Reload."))
        rl = QPushButton("Reload config"); rl.clicked.connect(self.a_reload_config); al.addWidget(rl); al.addStretch(1)
        tabs.addTab(aw, "Files and config")
        d.show(); self._prefs = d

    # ---- context menu (right click)
    def context_menu(self, gpos):
        m = QMenu(self)
        m.addAction("Open file(s)...", lambda: self.do("open_files"))
        m.addAction("Open folder...", lambda: self.do("open_folder"))
        m.addAction("Open URL...", lambda: self.do("open_url"))
        m.addAction("Open subtitle...", lambda: self.do("open_sub"))
        m.addSeparator()
        m.addAction("Play / Pause", lambda: self.do("toggle_pause"))
        m.addAction("Stop", lambda: self.do("stop"))
        m.addAction("Previous", lambda: self.do("prev"))
        m.addAction("Next", lambda: self.do("next"))
        m.addSeparator()
        tracks = self.mpv.track_list or []
        for kind, title, prop in (("audio", "Audio track", "aid"), ("sub", "Subtitles", "sid")):
            sub = m.addMenu(title)
            grp = QActionGroup(sub); grp.setExclusive(True)
            off = sub.addAction("Off"); off.setCheckable(True); grp.addAction(off)
            off.setChecked(not any(t.get("selected") for t in tracks if t["type"] == kind))
            off.triggered.connect(lambda _=False, p=prop: self.mpv.command("set", p, "no"))
            for t in (t for t in tracks if t["type"] == kind):
                label = f'{t["id"]}: {t.get("title") or t.get("lang") or "track"}'
                a = sub.addAction(label); a.setCheckable(True); grp.addAction(a)
                a.setChecked(bool(t.get("selected")))
                a.triggered.connect(lambda _=False, p=prop, i=t["id"]: self.mpv.command("set", p, str(i)))
        ar = m.addMenu("Aspect ratio")
        for label, val in (("Default", "-1"), ("16:9", "16:9"), ("4:3", "4:3"), ("21:9", "21:9"), ("1:1", "1:1")):
            ar.addAction(label, lambda v=val: self.mpv.command("set", "video-aspect-override", v))
        sp = m.addMenu("Speed")
        for s in (0.5, 0.75, 1.0, 1.25, 1.5, 2.0):
            sp.addAction(f"{s}x", lambda s=s: setattr(self.mpv, "speed", s))
        rp = m.addMenu("Repeat")
        g = QActionGroup(rp)
        for label, val in (("Off", "off"), ("One", "one"), ("All", "all")):
            a = rp.addAction(label); a.setCheckable(True); g.addAction(a); a.setChecked(self.repeat == val)
            a.triggered.connect(lambda _=False, v=val: setattr(self, "repeat", v))
        sh = m.addAction("Shuffle"); sh.setCheckable(True); sh.setChecked(self.shuffle)
        sh.triggered.connect(lambda c: setattr(self, "shuffle", c))
        m.addSeparator()
        m.addAction("Fullscreen\tEnter", lambda: self.do("toggle_fullscreen"))
        m.addAction("Slim (audio) mode\tCtrl+Alt+M", lambda: self.do("toggle_slim"))
        m.addAction("Always on top\tCtrl+T", lambda: self.do("toggle_on_top"))
        m.addAction("Playlist\tF6", lambda: self.do("toggle_playlist"))
        m.addAction("Screenshot\tCtrl+E", lambda: self.do("screenshot"))
        m.addSeparator()
        sk = m.addMenu("Skin")
        cur = self.skin.name if self.skin else "default"
        grp = QActionGroup(sk)
        for nm in ["default"] + list(self.discover_skins()):
            a = sk.addAction("Default (Qt)" if nm == "default" else nm); a.setCheckable(True); grp.addAction(a)
            a.setChecked(nm == cur)
            a.triggered.connect(lambda _=False, n=nm: self.a_skin_set(n))
        m.addAction("Preferences...\tF5", self.a_preferences)
        m.addAction("Reload config", self.a_reload_config)
        m.addAction("About", self.a_about)
        m.addSeparator()
        m.addAction("Quit", self.close)
        m.exec(gpos)

    # ---- drag & drop, shutdown
    def dragEnterEvent(self, e):
        if e.mimeData().hasUrls():
            e.acceptProposedAction()

    def dropEvent(self, e):
        self.add_paths([u.toLocalFile() or u.toString() for u in e.mimeData().urls()])

    def closeEvent(self, e):
        self.settings.setValue("volume", self.mpv.volume or 80)
        if self.cfg.settings.get("window", {}).get("remember_geometry", True) and not self.isFullScreen():
            self.settings.setValue("geometry", self.saveGeometry())
        self.save_position()
        self.view.shutdown()
        super().closeEvent(e)
