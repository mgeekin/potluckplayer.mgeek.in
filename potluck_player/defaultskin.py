# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Prateek Raj Gautam <prateekrajgautam@gmail.com>
"""The built-in default skin, "Potluck VFD": original artwork drawn in code, in the .dsf format the loader already reads.

Inspired by the look of the BlackBoxVFD skins for Daum PotPlayer (a dark panel, segmented VFD sliders, a bitmap digit
display, small codec labels) but NOT derived from them: every sprite is drawn here from scratch, and the layout is our own.
Because the sprites are drawn on demand, the accent colour is a parameter (Preferences > Appearance).

    build("#8b5cf6") -> bytes of a .dsf (zip: Main.png + VideoSkin.xml + CREDITS.txt)
"""
import io
import zipfile

from PySide6.QtCore import QBuffer, QByteArray, QIODevice, QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QFont, QImage, QLinearGradient, QPainter, QPainterPath, QPen

from . import icons

NAME = "Potluck VFD"
DEFAULT_ACCENT = "#8b5cf6"          # violet
SHEET_W, SHEET_H = 1100, 1400
GLYPH_ROW = 1300                    # 5x7 digit cells (loader convention: cell index * 5, see dsfskin.GLYPH_CELL)
VIDEO_Y, AUDIO_Y, CHAN_Y, TYPE_Y = 1330, 1340, 1350, 192      # label strips (loader convention)

# --- 5x7 bitmap digits for the time display (original, plain dot-matrix shapes)
FONT = {
    "0": "01110 10001 10011 10101 11001 10001 01110", "1": "00100 01100 00100 00100 00100 00100 01110",
    "2": "01110 10001 00001 00110 01000 10000 11111", "3": "11110 00001 00001 01110 00001 00001 11110",
    "4": "00010 00110 01010 10010 11111 00010 00010", "5": "11111 10000 11110 00001 00001 10001 01110",
    "6": "00110 01000 10000 11110 10001 10001 01110", "7": "11111 00001 00010 00100 01000 01000 01000",
    "8": "01110 10001 10001 01110 10001 10001 01110", "9": "01110 10001 10001 01111 00001 00010 01100",
    ":": "00000 00100 00100 00000 00100 00100 00000", ".": "00000 00000 00000 00000 00000 01100 01100",
    "-": "00000 00000 00000 11111 00000 00000 00000", " ": "00000 00000 00000 00000 00000 00000 00000",
}
GLYPH_CELL = {".": 9, " ": 10, ":": 21, "-": 22, **{str(d): 11 + d for d in range(10)}}

VIDEO_LABELS = {2: "MPEG4", 4: "MSM4", 5: "MSM4", 6: "MSM4", 7: "WMV", 8: "WMV", 9: "WMV", 10: "VC-1", 11: "H263",
                12: "H264", 13: "MPEG1", 14: "MPEG2", 16: "SVQ", 17: "SVQ", 19: "FLV", 20: "REAL", 21: "THEORA",
                22: "VP", 23: "TSCC", 25: "RAW", 26: "DV"}
AUDIO_LABELS = {0: "MP3", 1: "MP2", 2: "AC3", 3: "DTS", 4: "WMA", 5: "OGG", 7: "AAC", 8: "REAL", 10: "APE", 11: "TTA",
                12: "FLAC", 14: "MPC", 15: "PCM", 16: "THD"}
CHANNEL_LABELS = {0: "MONO", 1: "2.0", 2: "2.1", 3: "4.0", 4: "5.0", 5: "5.1", 6: "6.1", 7: "7.1"}
TYPE_LABELS = ["DVD", "CAM", "CAP", "ATV", "DTV", "ASF", "MKV", "REAL", "MP4", "OGG", "AVI", "MPG", "ETC"]


def _mix(a, b, t):
    return QColor(*(round(a.getRgb()[i] + (b.getRgb()[i] - a.getRgb()[i]) * t) for i in range(3)))


def _hex(c):
    return "#%02x%02x%02x" % c.getRgb()[:3]


class _Packer:
    """Shelf packer for the button sprites (each sprite = 3 states side by side)."""

    def __init__(self, x0=0, y0=300, width=1060):
        self.x, self.y, self.row, self.x0, self.width = x0, y0, 0, x0, width

    def alloc(self, w, h):
        if self.x + w > self.width:
            self.x, self.y, self.row = self.x0, self.y + self.row + 4, 0
        pos = (self.x, self.y)
        self.x += w + 4
        self.row = max(self.row, h)
        return pos


# ----------------------------------------------------------------------------- drawing helpers
def _glyph(p, name, cx, cy, size, color):
    """One symbol centred on (cx, cy): the shared vector icons (icons.py) plus a few extras, drawn on a 24x24 grid."""
    p.save()
    p.translate(cx - size / 2, cy - size / 2)
    p.scale(size / 24.0, size / 24.0)
    pen = QPen(color, 2.0, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)
    p.setPen(pen); p.setBrush(color)
    if name in icons.NAMES:
        icons._draw(p, name)
    elif name.startswith("t:"):
        f = QFont(); f.setBold(True); f.setPixelSize(15 if len(name) <= 3 else 11)
        p.setFont(f); p.setPen(color)
        p.drawText(QRectF(-2, 0, 28, 24), Qt.AlignCenter, name[2:])
    else:
        p.setBrush(Qt.NoBrush)
        if name == "menu":
            for y in (7, 12, 17):
                p.drawLine(QPointF(5, y), QPointF(19, y))
        elif name == "min":
            p.drawLine(QPointF(5, 18), QPointF(19, 18))
        elif name == "max":
            p.drawRect(QRectF(5, 5, 14, 14))
        elif name == "restore":
            p.drawRect(QRectF(5, 9, 10, 10)); p.drawLine(QPointF(9, 6), QPointF(19, 6)); p.drawLine(QPointF(19, 6), QPointF(19, 15))
        elif name == "close":
            p.drawLine(QPointF(6, 6), QPointF(18, 18)); p.drawLine(QPointF(18, 6), QPointF(6, 18))
        elif name == "minus":
            p.drawLine(QPointF(5, 12), QPointF(19, 12))
        elif name == "plus":
            p.drawLine(QPointF(5, 12), QPointF(19, 12)); p.drawLine(QPointF(12, 5), QPointF(12, 19))
        elif name == "dot":
            p.setBrush(color); p.drawEllipse(QRectF(7.5, 7.5, 9, 9))
        elif name == "eq":
            p.setBrush(color)
            for x, h in ((5, 10), (10.5, 16), (16, 7)):
                p.drawRoundedRect(QRectF(x, 20 - h, 3.5, h), 1, 1)
        elif name == "repeat":
            path = QPainterPath(); path.arcMoveTo(QRectF(5, 6, 14, 12), 40); path.arcTo(QRectF(5, 6, 14, 12), 40, 270); p.drawPath(path)
            p.setBrush(color); p.drawPolygon(icons._poly((15.5, 3), (20, 8), (13, 8.5)))
        elif name == "camera":
            p.drawRoundedRect(QRectF(3, 7, 18, 12), 2.5, 2.5); p.drawEllipse(QRectF(8.5, 9.5, 7, 7))
            p.setBrush(color); p.drawRect(QRectF(8, 4, 8, 3))
        elif name == "flag":
            p.drawLine(QPointF(7, 4), QPointF(7, 20)); p.setBrush(color); p.drawPolygon(icons._poly((7, 5), (19, 9), (7, 13)))
        elif name == "ctl":
            for y, k in ((6, 8), (12, 16), (18, 10)):
                p.drawLine(QPointF(4, y), QPointF(20, y)); p.setBrush(color); p.drawEllipse(QRectF(k - 2.4, y - 2.4, 4.8, 4.8)); p.setBrush(Qt.NoBrush)
        elif name == "pin":
            p.drawLine(QPointF(12, 5), QPointF(12, 19)); p.drawLine(QPointF(6, 11), QPointF(12, 5)); p.drawLine(QPointF(18, 11), QPointF(12, 5))
        elif name == "eye":
            p.drawEllipse(QRectF(3, 7.5, 18, 9)); p.setBrush(color); p.drawEllipse(QRectF(9.5, 9.5, 5, 5))
    p.restore()


def _plate(p, x, y, w, h, state, accent, radius=4.0):
    """Rounded button plate. state 0 normal, 1 hover/active (accent outline + glow), 2 pressed (accent fill)."""
    r = QRectF(x + 0.5, y + 0.5, w - 1, h - 1)
    g = QLinearGradient(0, y, 0, y + h)
    if state == 2:
        g.setColorAt(0, accent.lighter(115)); g.setColorAt(1, _mix(accent, QColor(0, 0, 0), 0.45))
    else:
        top, bot = (QColor("#2f3340"), QColor("#1c1e26")) if state == 1 else (QColor("#2a2d38"), QColor("#191b22"))
        g.setColorAt(0, top); g.setColorAt(1, bot)
    p.setBrush(g)
    p.setPen(QPen(accent if state == 1 else QColor("#08090c"), 1.0))
    p.drawRoundedRect(r, radius, radius)
    if state != 2:
        p.setPen(QPen(QColor(255, 255, 255, 38), 1.0))
        p.drawLine(QPointF(x + radius, y + 1.5), QPointF(x + w - radius, y + 1.5))
    if state == 1:
        glow = QColor(accent); glow.setAlpha(34)
        p.setPen(Qt.NoPen); p.setBrush(glow); p.drawRoundedRect(r.adjusted(1, 1, -1, -1), radius, radius)


def _button_sprite(p, x, y, w, h, glyph, accent, hi, plain=False):
    for st in range(3):
        bx = x + st * w
        if plain:                       # title-bar buttons: flat, no plate until hovered
            if st:
                _plate(p, bx + 1, y + 1, w - 2, h - 2, st, accent, 3.0)
        else:
            _plate(p, bx, y, w, h, st, accent)
        col = QColor("#0d0b16") if st == 2 else (hi if st == 1 else QColor("#a9afbd"))
        if glyph == "close" and st == 1:
            col = QColor("#ffffff")
        _glyph(p, glyph, bx + w / 2, y + h / 2, min(w, h) * (0.66 if h >= 20 else 0.74), col)


def _mark(p, x, y, w, h, accent, hi):
    """The logo mark (rounded square, play triangle) as the title bar's menu button, 3 states."""
    for st in range(3):
        bx = x + st * w
        s = min(w, h) - 4
        r = QRectF(bx + (w - s) / 2, y + (h - s) / 2, s, s)
        g = QLinearGradient(0, r.top(), 0, r.bottom()); g.setColorAt(0, QColor("#2a2d3a")); g.setColorAt(1, QColor("#0b0c10"))
        p.setPen(QPen(accent if st else QColor("#4a4f62"), 1.0)); p.setBrush(g)
        p.drawRoundedRect(r, 4, 4)
        tri = icons._poly((r.left() + s * 0.34, r.top() + s * 0.24), (r.left() + s * 0.74, r.center().y()), (r.left() + s * 0.34, r.bottom() - s * 0.24))
        p.setPen(Qt.NoPen); p.setBrush(_mix(accent, QColor(255, 255, 255), 0.25) if st == 2 else accent); p.drawPolygon(tri)


def _tab(p, x, y, accent, hi, right_pointing):
    """6x64 playlist tab, 3 states: quiet, accent, bright accent. An arrow in the middle shows the direction."""
    for st in range(3):
        bx = x + st * 6
        body = [QColor("#3a3e4b"), accent, hi][st]
        p.setPen(Qt.NoPen); p.setBrush(QColor("#0a0b0e")); p.drawRoundedRect(QRectF(bx, y, 6, 64), 2, 2)
        p.setBrush(body); p.drawRoundedRect(QRectF(bx + 1, y + 1, 4, 62), 1.5, 1.5)
        a = QColor("#0d0b16") if st else QColor("#b4bac8")
        p.setBrush(a)
        if right_pointing:
            p.drawPolygon(icons._poly((bx + 2, y + 28), (bx + 4.4, y + 32), (bx + 2, y + 36)))
        else:
            p.drawPolygon(icons._poly((bx + 4.4, y + 28), (bx + 2, y + 32), (bx + 4.4, y + 36)))


def _label_cell(p, x, y, w, h, text, hi, dim):
    p.setPen(QPen(dim, 1)); p.setBrush(QColor("#08090c")); p.drawRect(QRectF(x + 0.5, y + 0.5, w - 2, h - 1.5))
    f = QFont(); f.setBold(True); f.setPixelSize(7)
    p.setFont(f); p.setPen(hi)
    p.drawText(QRectF(x, y, w - 1, h - 1), Qt.AlignCenter, text)


# ----------------------------------------------------------------------------- the skin
def build(accent_hex=DEFAULT_ACCENT):
    accent = QColor(accent_hex)
    if not accent.isValid():
        accent = QColor(DEFAULT_ACCENT)
    hi = _mix(accent, QColor(255, 255, 255), 0.55)          # bright VFD colour (digits, labels, slider tips)
    dim = _mix(QColor("#050506"), hi, 0.42)
    img = QImage(SHEET_W, SHEET_H, QImage.Format_ARGB32)
    img.fill(Qt.transparent)
    p = QPainter(img)
    p.setRenderHints(QPainter.Antialiasing | QPainter.TextAntialiasing)

    # --- frame art -------------------------------------------------------------------------------------------
    # title strip 320x28 (margins 14/14)
    g = QLinearGradient(0, 0, 0, 28); g.setColorAt(0, QColor("#242732")); g.setColorAt(1, QColor("#101116"))
    p.fillRect(0, 0, 320, 28, g)
    p.fillRect(0, 0, 320, 1, QColor(255, 255, 255, 40)); p.fillRect(0, 27, 320, 1, QColor("#05060a"))
    p.fillRect(0, 26, 320, 1, _mix(QColor("#101116"), accent, 0.55))
    # bar strip 480x71 at y=100 (left 340 fixed, 80 px middle that tiles, right 60)
    BY = 100
    g = QLinearGradient(0, BY, 0, BY + 71); g.setColorAt(0, QColor("#22252f")); g.setColorAt(1, QColor("#0e0f13"))
    p.fillRect(0, BY, 480, 71, g)
    p.fillRect(0, BY, 480, 1, QColor(255, 255, 255, 36)); p.fillRect(0, BY + 70, 480, 1, QColor("#04050a"))
    for x0, y0, w0, h0 in ((166, 20, 146, 34),):             # recessed display panel (inside the fixed left part)
        p.setPen(QPen(QColor("#2b2e3a"), 1)); p.setBrush(QColor("#06070a"))
        p.drawRoundedRect(QRectF(x0 + 0.5, BY + y0 + 0.5, w0, h0), 3, 3)
    # borders: bottom 64x5 (y=180), left/right 5x64 (y=210)
    g = QLinearGradient(0, 180, 0, 185); g.setColorAt(0, QColor("#1b1d25")); g.setColorAt(1, QColor("#05060a"))
    p.fillRect(0, 180, 64, 5, g)
    for x0 in (0, 10):
        g = QLinearGradient(x0, 0, x0 + 5, 0)
        g.setColorAt(0, QColor("#1b1d25") if x0 == 0 else QColor("#05060a")); g.setColorAt(1, QColor("#05060a") if x0 == 0 else QColor("#1b1d25"))
        p.fillRect(x0, 210, 5, 64, g)
    # accent swatch the loader samples for the text colour (Label ColorX/ColorY)
    p.fillRect(300, SHEET_H - 12, 4, 4, hi)

    # --- digits and label strips ------------------------------------------------------------------------------
    for ch, rows in FONT.items():
        cell = GLYPH_CELL[ch]
        for ry, row in enumerate(rows.split()):
            for rx, bit in enumerate(row):
                if bit == "1":
                    p.fillRect(cell * 5 + rx, GLYPH_ROW + ry, 1, 1, hi)
    for idx, text in VIDEO_LABELS.items():
        _label_cell(p, idx * 32, VIDEO_Y, 32, 9, text, hi, dim)
    for idx, text in AUDIO_LABELS.items():
        _label_cell(p, idx * 23, AUDIO_Y, 23, 9, text, hi, dim)
    for idx, text in CHANNEL_LABELS.items():
        _label_cell(p, idx * 23, CHAN_Y, 23, 9, text, hi, dim)
    for idx, text in enumerate(TYPE_LABELS):
        _label_cell(p, idx * 23, TYPE_Y, 23, 9, text, hi, dim)

    # --- buttons ----------------------------------------------------------------------------------------------
    pk = _Packer()
    xml_title, xml_bar = [], []

    def sprite(w, h, glyph, plain=False):
        x, y = pk.alloc(w * 3, h)
        _button_sprite(p, x, y, w, h, glyph, accent, hi, plain)
        return x, y

    def attrs(**k):
        return " ".join(f"{a}='{v}'" for a, v in k.items())

    def title_btn(cmd, tip, left, glyph, w=28, h=20, top=4):
        x, y = sprite(w, h, glyph, plain=True)
        xml_title.append(f"<Button {attrs(CmdID=cmd, Tooltip=tip, Left=left, Top=top, Width=w, Height=h, ImageLeft=x, ImageTop=y)}/>")

    def bar_btn(cmd, tip, left, top, w, h, glyph, alt=None):
        x, y = sprite(w, h, glyph)
        a = dict(CmdID=cmd, Tooltip=tip, Left=left, Top=top, Width=w, Height=h, ImageLeft=x, ImageTop=y)
        if alt:
            a["AltCmdID"] = alt
        xml_bar.append(f"<Button {attrs(**a)}/>")

    # title bar: logo menu button at the left, window buttons at the right
    mx, my = pk.alloc(36 * 3, 22)
    _mark(p, mx, my, 36, 22, accent, hi)
    xml_title.append(f"<Button {attrs(CmdID='CMD_POPUP_USER_MENU', Tooltip='Menu', Left=4, Top=3, Width=36, Height=22, ImageLeft=mx, ImageTop=my)}/>")
    xml_title.append(f"<Label {attrs(CmdID='CMD_TITLE_MESSAGE', Left=48, Top=6, Width=-190, Height=16, ColorX=300, ColorY=SHEET_H - 12)}/>")
    title_btn("ID_SKIN_AUTO_HIDE", "Hide skin (Ctrl+Shift+S)", -158, "eye")
    title_btn("ID_ETC_NEXTONTOP", "Always on top", -128, "pin")
    title_btn("CMD_MIN_WINDOW", "Minimize", -98, "min")
    title_btn("CMD_MAX_WINDOW", "Maximize", -68, "max")
    title_btn("CMD_RESTORE_WINDOW", "Restore", -68, "restore")
    title_btn("ID_APP_EXIT", "Close", -38, "close")

    # advanced control bar
    xml_bar += [
        f"<Slider {attrs(CmdID='CMD_TIMEBAR_CTRL', Tooltip='Seek', Left=10, Top=4, Width=-134, Height=13)}/>",
        f"<Slider {attrs(CmdID='CMD_VOLUME_CTRL', Tooltip='Volume', Left=-90, Top=4, Width=78, Height=13)}/>",
        f"<Slider {attrs(CmdID='CMD_SPEED_CTRL', Tooltip='Speed', Left=74, Top=54, Width=76, Height=12)}/>",
    ]
    bar_btn("ID_AUDIO_MUTE", "Mute", -120, 4, 26, 13, "mute")
    for cmd, tip, left, glyph in (("ID_PROCESS_PREV", "Previous file", 10, "prev"), ("CMD_MEDIA_PLAY", "Play", 40, "play"),
                                  ("CMD_MEDIA_PAUSE", "Pause", 40, "pause"), ("CMD_MEDIA_CLOSE", "Stop", 70, "stop"),
                                  ("ID_PROCESS_NEXT", "Next file", 100, "next"), ("ID_OPEN_FILE", "Open file(s)", 130, "open")):
        bar_btn(cmd, tip, left, 21, 28, 26, glyph)
    # display: remaining time over elapsed time, codec labels
    xml_bar += [
        f"<PicLabel {attrs(CmdID='CMD_CURRENTTIME_MESSAGE', Left=172, Top=22, Width=56, Height=14, ImageTop=GLYPH_ROW)}/>",
        f"<PicLabel {attrs(CmdID='CMD_LEFTTIME_MESSAGE', Left=172, Top=37, Width=56, Height=14, ImageTop=GLYPH_ROW)}/>",
        f"<Image {attrs(CmdID='CMD_PLAY_FILE_TYPE', Left=236, Top=24, Width=23, Height=9)}/>",
        f"<PicLabel {attrs(CmdID='CMD_VIDEO_CODEC_FOURCC_MESSAGE', Left=262, Top=24, Width=32, Height=9)}/>",
        f"<PicLabel {attrs(CmdID='CMD_AUDIO_CODEC_TAG_MESSAGE', Left=236, Top=38, Width=23, Height=9)}/>",
        f"<PicLabel {attrs(CmdID='CMD_AUDIO_IN_NUM_CHANNEL_MESSAGE', Left=262, Top=38, Width=23, Height=9)}/>",
    ]
    # right-hand utilities
    for cmd, tip, left, glyph in (("CMD_POPUP_USER_MENU", "Menu", -36, "menu"), ("ID_CONTROL_BOX_WINDOW", "Video controls", -62, "ctl"),
                                  ("ID_PLAYLIST_WINDOW", "Playlist (F6)", -88, "playlist"), ("ID_CAPTION_VISIBLE", "Subtitles on/off", -114, "t:CC"),
                                  ("ID_VIDEO_IMAGE_CAPTURE", "Screenshot", -140, "camera")):
        bar_btn(cmd, tip, left, 25, 22, 22, glyph)
    # bottom row: speed, frame step, A-B repeat, bookmarks | EQ, normalizer, repeat
    for cmd, tip, left, glyph in (("ID_PLAY_SPEED_SLOWER", "Slower", 10, "minus"), ("ID_PLAY_SPEED_NORMAL", "Normal speed", 30, "dot"),
                                  ("ID_PLAY_SPEED_FASTER", "Faster", 50, "plus"), ("ID_PLAY_PREV_FRAME", "Previous frame", 158, "prev"),
                                  ("ID_PLAY_NEXT_FRAME", "Next frame", 178, "next"), ("ID_PLAY_REPEAT_START_SET", "Repeat start (A)", 206, "t:A"),
                                  ("ID_PLAY_REPEAT_RESET", "Clear A-B repeat", 226, "close"), ("ID_PLAY_REPEAT_STOP_SET", "Repeat end (B)", 246, "t:B"),
                                  ("ID_BOOKMARK_PREV", "Previous bookmark", 276, "prev"), ("ID_BOOKMARK_ADD", "Add bookmark", 296, "flag"),
                                  ("ID_BOOKMARK_NEXT", "Next bookmark", 316, "next")):
        bar_btn(cmd, tip, left, 51, 18, 15, glyph)
    for cmd, tip, left, glyph in (("ID_AUDIO_EQULIZER", "Equalizer on/off", -96, "eq"), ("ID_AUDIO_NORMALIZE", "Volume normalizer", -76, "t:N"),
                                  ("ID_PLAYBACK_REPEAT", "Repeat mode", -56, "repeat"), ("ID_ETC_NEXTONTOP", "Always on top", -36, "pin")):
        bar_btn(cmd, tip, left, 51, 18, 15, glyph)

    # playlist tabs on the right border
    tx_open, ty_open = pk.alloc(18, 64)
    _tab(p, tx_open, ty_open, accent, hi, right_pointing=False)
    tx_close, ty_close = pk.alloc(18, 64)
    _tab(p, tx_close, ty_close, accent, hi, right_pointing=True)
    p.end()

    xml = f"""<?xml version="1.0" encoding="utf-8"?>
<!-- {NAME}: original skin generated by Potluck Player. Inspired by VFD-style PotPlayer skins; no third-party artwork. -->
<Skin Name="{NAME}">
<MainSkinArea>
<Static {attrs(Align='Top', Height=28, ImageLeft=0, ImageTop=0, ImageWidth=320, ImageHeight=28, LeftMargin=14, RightMargin=14)}>
{chr(10).join(xml_title)}
</Static>
<Static {attrs(Align='Left', Width=5, ImageLeft=0, ImageTop=210, ImageWidth=5, ImageHeight=64)}/>
<Static {attrs(Align='Right', Width=5, State='BORDER', ImageLeft=10, ImageTop=210, ImageWidth=5, ImageHeight=64)}>
<Button {attrs(CmdID='CMD_ATTACH_WINDOW_OPEN', Tooltip='Open the playlist', Width=6, Height=64, ImageLeft=tx_open, ImageTop=ty_open)}/>
<Button {attrs(CmdID='CMD_PLAYLIST_WINDOW_CLOSE', Tooltip='Close the playlist', Width=6, Height=64, ImageLeft=tx_close, ImageTop=ty_close)}/>
</Static>
<Static {attrs(Align='Bottom', Height=5, ImageLeft=0, ImageTop=180, ImageWidth=64, ImageHeight=5, LeftMargin=2, RightMargin=2)}/>
<Static {attrs(Align='Bottom', Height=71, ImageLeft=0, ImageTop=BY, ImageWidth=480, ImageHeight=71, LeftMargin=340, RightMargin=60)}>
{chr(10).join(xml_bar)}
</Static>
</MainSkinArea>
</Skin>
"""
    ba, buf = QByteArray(), None
    buf = QBuffer(ba); buf.open(QIODevice.WriteOnly); img.save(buf, "PNG"); buf.close()
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("Main.png", bytes(ba))
        z.writestr("VideoSkin.xml", xml)
        z.writestr("CREDITS.txt", f"{NAME}: original artwork by the Potluck Player project (GPL-3.0-or-later), drawn in code.\n"
                                  "Inspired by the look of the BlackBoxVFD skins for Daum PotPlayer; none of their artwork is used.\n")
    return out.getvalue()
