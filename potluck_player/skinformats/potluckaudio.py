# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Prateek Raj Gautam <prateekrajgautam@gmail.com>
"""The built-in ORIGINAL compact audio skins, inspired by the gunmetal look of JetAudio but drawn from scratch in code (none of its artwork):
  Potluck Audio  480x244: a display on top, a seek bar, a row of round transport buttons, a volume slider
  Potluck Bar    560x58 : JetAudio-style slim bar: transport buttons, a small display with title/time/remaining, seek line, volume
build(accent) / build_bar(accent) -> AudioSkin. Like the video skin Potluck VFD, the accent colour is a parameter."""
from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QFont, QImage, QLinearGradient, QPainter, QPen, QPixmap

from ..defaultskin import DEFAULT_ACCENT, _glyph, _mix
from .model import AudioSkin, Gadget

NAME = "Potluck Audio"
BAR_NAME = "Potluck Bar"
W, H = 480, 244
BW, BH = 560, 58


def _pix(w, h, draw):
    img = QImage(w, h, QImage.Format_ARGB32)
    img.fill(Qt.transparent)
    p = QPainter(img)
    p.setRenderHints(QPainter.Antialiasing | QPainter.TextAntialiasing)
    draw(p)
    p.end()
    return QPixmap.fromImage(img)


class _Kit:
    """Sprite drawing shared by both skins, bound to one accent colour."""

    def __init__(self, accent_hex):
        self.accent = QColor(accent_hex)
        if not self.accent.isValid():
            self.accent = QColor(DEFAULT_ACCENT)
        self.hi = _mix(self.accent, QColor(255, 255, 255), 0.55)
        self.deep = _mix(self.accent, QColor(0, 0, 0), 0.5)

    def plate(self, p, w, h, st, round_=True, flat=False):
        if flat and st == 0:
            return
        r = QRectF(0.5, 0.5, w - 1, h - 1)
        g = QLinearGradient(0, 0, 0, h)
        if st == 2:
            g.setColorAt(0, self.accent.lighter(115)); g.setColorAt(1, self.deep)
        else:
            g.setColorAt(0, QColor("#585d69") if st else QColor("#4d515c")); g.setColorAt(1, QColor("#25272e"))
        p.setBrush(g); p.setPen(QPen(self.accent if st == 1 else QColor("#0a0b0e"), 1.2))
        p.drawEllipse(r) if round_ else p.drawRoundedRect(r, 5, 5)
        if st != 2:
            p.setPen(QPen(QColor(255, 255, 255, 50), 1)); p.setBrush(Qt.NoBrush)
            p.drawArc(QRectF(3, 2, w - 6, h - 6), 40 * 16, 100 * 16) if round_ else p.drawLine(QPointF(5, 2), QPointF(w - 5, 2))

    def states(self, w, h, glyph, round_=True, flat=False, lit=False):
        out = {}
        for key, st in (("normal", 0), ("hover", 1), ("pressed", 2)):
            def d(p, st=st):
                self.plate(p, w, h, st, round_, flat)
                col = QColor("#0d0b16") if st == 2 else (self.hi if (lit or st == 1) else QColor("#c4c9d6"))
                _glyph(p, glyph, w / 2, h / 2, min(w, h) * 0.5, col)
            out[key] = _pix(w, h, d)
        out["disabled"] = out["normal"]
        return out

    def track(self, w, h, filled):
        def d(p):
            if filled:
                g = QLinearGradient(0, 0, w, 0); g.setColorAt(0, self.deep); g.setColorAt(1, self.accent)
                p.setPen(Qt.NoPen); p.setBrush(g); p.drawRoundedRect(QRectF(0, 0, w, h), h / 2, h / 2)
        return _pix(w, h, d)

    def thumb(self, w, h, st):
        def d(p):
            g = QLinearGradient(0, 0, 0, h)
            g.setColorAt(0, self.accent.lighter(125) if st else self.hi); g.setColorAt(1, self.deep if st != 1 else self.accent)
            p.setBrush(g); p.setPen(QPen(QColor("#0a0b0e"), 1)); p.drawRoundedRect(QRectF(0.5, 0.5, w - 1, h - 1), 4, 4)
        return _pix(w, h, d)

    def slider(self, name, x, y, w, h, bind, tw, th):
        return Gadget("slider", name, x, y, w, h, [{"normal": self.thumb(tw, th, 0), "hover": self.thumb(tw, th, 1), "pressed": self.thumb(tw, th, 2)}],
                      bind=bind, track=self.track(w, h, False), fill=self.track(w, h, True))

    def button(self, gl, name, x, y, w, h, glyphs, action, args=(), bind=None, round_=True, flat=False, lit=()):
        sts = [self.states(w, h, g, round_, flat, i in lit) for i, g in enumerate(glyphs)]     # `lit`: state numbers drawn in the accent
        gl.append(Gadget("button", name, x, y, w, h, sts, action, list(args), bind))

    def text(self, name, x, y, w, h, bind, size, bold=False, color=None, halign=0):
        c = _hex(color or self.hi)
        return Gadget("text", name, x, y, w, h, bind=bind, text=dict(font="", size=size, bold=bold, italic=False, color=c, hover=c, halign=halign, valign=1))


def build(accent_hex=DEFAULT_ACCENT):
    k = _Kit(accent_hex)
    accent, hi, deep = k.accent, k.hi, k.deep

    def bg(p):
        g = QLinearGradient(0, 0, 0, H); g.setColorAt(0, QColor("#4b4f59")); g.setColorAt(0.5, QColor("#30333b")); g.setColorAt(1, QColor("#1f2126"))
        p.setPen(QPen(QColor("#0b0c0f"), 1)); p.setBrush(g); p.drawRoundedRect(QRectF(0.5, 0.5, W - 1, H - 1), 14, 14)
        p.setPen(QPen(QColor(255, 255, 255, 46), 1)); p.setBrush(Qt.NoBrush); p.drawRoundedRect(QRectF(1.5, 1.5, W - 3, H - 3), 13, 13)
        f = QFont(); f.setBold(True); f.setPixelSize(12); p.setFont(f); p.setPen(QColor("#c9ced9"))
        p.drawText(QRectF(16, 6, 200, 18), Qt.AlignLeft | Qt.AlignVCenter, "Potluck Player")
        p.setBrush(QColor("#05060a")); p.setPen(QPen(_mix(QColor("#05060a"), accent, 0.45), 1))      # display panel
        p.drawRoundedRect(QRectF(16.5, 36.5, 447, 94), 7, 7)
        p.setPen(QPen(QColor("#0a0b0e"), 1)); p.setBrush(QColor("#0d0e12"))                           # seek and volume grooves
        p.drawRoundedRect(QRectF(16.5, 146.5, 447, 11), 5.5, 5.5)
        p.drawRoundedRect(QRectF(425.5, 197.5, 42, 7), 3.5, 3.5)
    gl = []
    k.button(gl, "Minimize", 414, 5, 24, 20, ["min"], "minimize", round_=False, flat=True)
    k.button(gl, "Close", 442, 5, 24, 20, ["close"], "quit", round_=False, flat=True)
    gl.append(k.text("Title", 28, 42, 424, 22, "title", 15))
    gl.append(k.text("Time", 28, 72, 216, 52, "time", 44, bold=True))
    gl.append(k.slider("Seek", 17, 147, 445, 9, "seek", 18, 20))
    gl.append(k.slider("Volume", 426, 198, 40, 5, "volume", 10, 16))
    k.button(gl, "Open", 16, 182, 40, 40, ["open"], "open_files")
    k.button(gl, "Repeat", 64, 190, 30, 28, ["repeat", "t:1", "repeat"], "cycle_repeat", bind="repeat", round_=False, lit=(1, 2))
    k.button(gl, "Shuffle", 98, 190, 30, 28, ["t:S", "t:S"], "shuffle_toggle", bind="shuffle", round_=False, lit=(1,))
    k.button(gl, "Previous", 150, 176, 46, 46, ["prev"], "prev")
    k.button(gl, "Play", 206, 168, 62, 62, ["play", "pause"], "toggle_pause", bind="playstate")
    k.button(gl, "Stop", 278, 176, 46, 46, ["stop"], "stop")
    k.button(gl, "Next", 334, 176, 46, 46, ["next"], "next")
    k.button(gl, "Mute", 392, 188, 28, 28, ["volume", "mute"], "toggle_mute", bind="mute")
    return AudioSkin(name=NAME, size=(W, H), background=_pix(W, H, bg), gadgets=gl, spectrum=(254, 46, 198, 74, {"dot": _hex(deep)}),
                     source="builtin", drag_height=30)


def build_bar(accent_hex=DEFAULT_ACCENT):
    """JetAudio-style slim bar (560x58): [prev play stop next] [ title / time ... remaining / seek ] [mute volume] [min close]."""
    k = _Kit(accent_hex)
    accent, deep = k.accent, k.deep

    def bg(p):
        g = QLinearGradient(0, 0, 0, BH); g.setColorAt(0, QColor("#4b4f59")); g.setColorAt(0.55, QColor("#30333b")); g.setColorAt(1, QColor("#1f2126"))
        p.setPen(QPen(QColor("#0b0c0f"), 1)); p.setBrush(g); p.drawRoundedRect(QRectF(0.5, 0.5, BW - 1, BH - 1), 11, 11)
        p.setPen(QPen(QColor(255, 255, 255, 46), 1)); p.setBrush(Qt.NoBrush); p.drawRoundedRect(QRectF(1.5, 1.5, BW - 3, BH - 3), 10, 10)
        p.setBrush(QColor("#05060a")); p.setPen(QPen(_mix(QColor("#05060a"), accent, 0.45), 1))      # the small display
        p.drawRoundedRect(QRectF(172.5, 6.5, 250, 45), 6, 6)
        p.setPen(QPen(QColor("#0a0b0e"), 1)); p.setBrush(QColor("#0d0e12"))                           # seek and volume grooves
        p.drawRoundedRect(QRectF(180.5, 41.5, 234, 7), 3.5, 3.5)
        p.drawRoundedRect(QRectF(463.5, 28.5, 58, 7), 3.5, 3.5)
    gl = []
    k.button(gl, "Previous", 12, 13, 32, 32, ["prev"], "prev")
    k.button(gl, "Play", 48, 7, 44, 44, ["play", "pause"], "toggle_pause", bind="playstate")
    k.button(gl, "Stop", 96, 13, 32, 32, ["stop"], "stop")
    k.button(gl, "Next", 132, 13, 32, 32, ["next"], "next")
    gl.append(k.text("Title", 180, 9, 234, 17, "title", 12))
    gl.append(k.text("Time", 180, 24, 110, 17, "time", 14, bold=True))
    gl.append(k.text("Remaining", 292, 24, 122, 17, "remaining", 12, color=_mix(QColor("#05060a"), k.hi, 0.6), halign=2))
    gl.append(k.slider("Seek", 181, 42, 232, 5, "seek", 12, 14))
    k.button(gl, "Mute", 432, 16, 26, 26, ["volume", "mute"], "toggle_mute", bind="mute")
    gl.append(k.slider("Volume", 464, 29, 56, 5, "volume", 9, 14))
    k.button(gl, "Minimize", 526, 5, 16, 14, ["min"], "minimize", round_=False, flat=True)
    k.button(gl, "Close", 542, 5, 14, 14, ["close"], "quit", round_=False, flat=True)
    return AudioSkin(name=BAR_NAME, size=(BW, BH), background=_pix(BW, BH, bg), gadgets=gl, source="builtin", drag_height=0)


def _hex(c):
    return "#%02x%02x%02x" % c.getRgb()[:3]
