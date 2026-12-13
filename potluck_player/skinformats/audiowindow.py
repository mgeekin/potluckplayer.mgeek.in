# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Prateek Raj Gautam <prateekrajgautam@gmail.com>
"""AudioSkinWindow: draws an AudioSkin (see model.py) in a frameless, translucent window and drives the Player with it."""
from PySide6.QtCore import QRect, Qt, QTimer
from PySide6.QtGui import QColor, QCursor, QFont, QPainter
from PySide6.QtWidgets import QApplication, QWidget

REPEAT_STATE = {"off": 0, "one": 1, "all": 2}


def _clock(t):
    t = max(0, int(t or 0))
    return f"{t // 3600}:{t % 3600 // 60:02d}:{t % 60:02d}" if t >= 3600 else f"{t // 60:02d}:{t % 60:02d}"


class AudioSkinWindow(QWidget):
    def __init__(self, player, skin):
        super().__init__(None, Qt.Window | Qt.FramelessWindowHint)
        self.p, self.skin = player, skin
        self.setWindowTitle(player.cfg.app_name)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setFixedSize(*skin.size)
        self.setMouseTracking(True)
        self.setAcceptDrops(True)
        self.hover = self.down = self.drag_value = None
        self.on_top = False
        t = QTimer(self); t.timeout.connect(self.update); t.start(120)

    # ---- state -> what to draw
    def _logical(self, g):
        b, p = g.bind, self.p
        if b == "playstate":
            return 0 if p.st.paused else 1
        if b == "mute":
            return 1 if p.st.mute else 0
        if b == "repeat":
            return REPEAT_STATE.get(p.repeat, 0)
        if b == "shuffle":
            return 1 if p.shuffle else 0
        if b == "ontop":
            return 1 if self.on_top else 0
        return 0

    def _value(self, g):
        st = self.p.st
        if g.bind == "seek":
            return (st.pos / st.dur) if st.dur else 0.0
        if g.bind == "volume":
            return max(0.0, min(1.0, (st.volume or 0) / 100.0))
        return 0.0

    def _text(self, g):
        st = self.p.st
        if g.bind == "title":
            i = self.p.index
            return self.p.items[i].replace("\\", "/").rsplit("/", 1)[-1] if 0 <= i < len(self.p.items) else self.p.cfg.app_name
        if g.bind == "time":
            return _clock(st.pos)
        if g.bind == "remaining":
            return "-" + _clock(max(0, st.dur - st.pos))
        return ""

    def _rect(self, g):
        return QRect(g.x, g.y, g.w, g.h)

    def _thumb_rect(self, g, v):
        th = g.states[0]["normal"]
        if g.vertical:
            span = g.h - th.height() - 2 * g.offset
            return QRect(g.x + (g.w - th.width()) // 2, g.y + g.offset + int((1 - v) * span), th.width(), th.height())
        span = g.w - th.width() - 2 * g.offset
        return QRect(g.x + g.offset + int(v * span), g.y + (g.h - th.height()) // 2, th.width(), th.height())

    # ---- painting
    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHints(QPainter.Antialiasing | QPainter.TextAntialiasing)
        p.drawPixmap(0, 0, self.skin.background)
        sp = self.skin.spectrum
        if sp:                                       # idle dot grid only: there is no spectrum analyzer
            x, y, w, h, c = sp
            col = QColor(c["dot"]); col.setAlpha(150)
            for yy in range(y + 2, y + h - 1, 4):
                for xx in range(x + 2, x + w - 1, 4):
                    p.fillRect(xx, yy, 2, 2, col)
        for g in self.skin.gadgets:
            if g.kind in ("button", "static"):
                st = g.states[min(self._logical(g), len(g.states) - 1)]
                key = "pressed" if (self.down is g and self.hover is g) else "hover" if (self.hover is g and g.kind == "button") else "normal"
                p.drawPixmap(g.x, g.y, st[key])
            elif g.kind == "slider":
                v = self._value(g) if self.drag_value is None or self.down is not g else self.drag_value
                if g.frames:
                    p.drawPixmap(g.x, g.y, g.frames[min(len(g.frames) - 1, int(v * (len(g.frames) - 1) + 0.5))])
                else:
                    p.drawPixmap(g.x, g.y, g.track)
                    if g.fill:
                        tr = self._thumb_rect(g, v)
                        p.drawPixmap(g.x, g.y, g.fill, 0, 0, max(0, tr.center().x() - g.x), g.fill.height())
                tr = self._thumb_rect(g, v)
                key = "pressed" if self.down is g else "hover" if self.hover is g else "normal"
                p.drawPixmap(tr.topLeft(), g.states[0][key])
            elif g.kind == "digits":
                self._paint_digits(p, g)
            elif g.kind == "text":
                t = g.text
                f = QFont(t.get("font") or "")
                f.setPixelSize(max(6, t.get("size", 10))); f.setBold(t.get("bold", False)); f.setItalic(t.get("italic", False))
                p.setFont(f); p.setPen(QColor(t["hover"] if self.hover is g else t["color"]))
                al = {0: Qt.AlignLeft, 1: Qt.AlignHCenter, 2: Qt.AlignRight}.get(t.get("halign", 0), Qt.AlignLeft) | Qt.AlignVCenter
                p.drawText(self._rect(g), al | Qt.TextSingleLine, self._text(g))

    def _paint_digits(self, p, g):
        s = _clock(self.p.st.pos).rjust(5, "0")[-5:] if self.p.st.pos < 3600 else _clock(self.p.st.pos)[-5:]
        x = g.x
        for ch in s:
            pm = g.digits[10] if ch == ":" else g.digits[int(ch)]
            p.drawPixmap(x, g.y, pm); x += pm.width() + (3 if ch != ":" else 0)

    # ---- mouse
    def _at(self, pos):
        for g in reversed(self.skin.gadgets):
            if g.kind in ("button", "slider") and self._rect(g).contains(pos):
                return g
        return None

    def mouseMoveEvent(self, e):
        pos = e.position().toPoint()
        if self.down is not None and self.down.kind == "slider":
            self.drag_value = self._slider_value(self.down, pos)
            if self.down.bind == "volume":
                self.p.run("set_volume", [self.drag_value * 100])
        else:
            self.hover = self._at(pos)
        self.setCursor(Qt.PointingHandCursor if self.hover else Qt.ArrowCursor)
        self.update()

    def _slider_value(self, g, pos):
        th = g.states[0]["normal"]
        if g.vertical:
            span = max(1, g.h - th.height() - 2 * g.offset)
            return 1 - max(0.0, min(1.0, (pos.y() - g.y - g.offset - th.height() / 2) / span))
        span = max(1, g.w - th.width() - 2 * g.offset)
        return max(0.0, min(1.0, (pos.x() - g.x - g.offset - th.width() / 2) / span))

    def mousePressEvent(self, e):
        pos = e.position().toPoint()
        if e.button() == Qt.RightButton:
            return self.p.context_menu(e.globalPosition().toPoint())
        g = self._at(pos)
        if g is None:
            if e.button() == Qt.LeftButton and (not self.skin.drag_height or pos.y() < self.skin.drag_height) and self.windowHandle():
                self.windowHandle().startSystemMove()
            return
        self.down = self.hover = g
        if g.kind == "slider":
            self.drag_value = self._slider_value(g, pos)
        self.update()

    def mouseReleaseEvent(self, e):
        g, self.down = self.down, None
        if g is None:
            return
        pos = e.position().toPoint()
        if g.kind == "slider":
            if g.bind == "seek" and self.drag_value is not None:
                self.p.run("seek_fraction", [self.drag_value])
            self.drag_value = None
        elif g.action and self._rect(g).contains(pos):
            self.trigger(g.action, g.args)
        self.hover = self._at(pos)
        self.update()

    def trigger(self, action, args):
        p = self.p
        if action == "quit":
            self.close()
        elif action == "minimize":
            self.showMinimized()
        elif action == "toggle_on_top":
            self.on_top = not self.on_top
            self.setWindowFlag(Qt.WindowStaysOnTopHint, self.on_top); self.show()
        elif action == "menu":
            p.context_menu(QCursor.pos())
        elif action == "show_main_window":
            p.setVisible(not p.isVisible())
        else:
            p.run(action, args)

    def leaveEvent(self, _):
        self.hover = None; self.update()

    def wheelEvent(self, e):
        self.p.run("volume", [5 if e.angleDelta().y() > 0 else -5])

    def dragEnterEvent(self, e):
        if e.mimeData().hasUrls():
            e.acceptProposedAction()

    def dropEvent(self, e):
        self.p.open_paths([u.toLocalFile() or u.toString() for u in e.mimeData().urls()], enqueue=bool(e.modifiers() & Qt.ShiftModifier))

    def closeEvent(self, e):
        if getattr(self, "replacing", False):         # switching to another skin: just go away
            return e.accept()
        self.p.audio = None
        self.p.close()
        e.accept()
        QApplication.quit()
