# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Prateek Raj Gautam <prateekrajgautam@gmail.com>
"""Built-in vector icon set for the plain (Default Qt) skin.

Drawn with QPainter on a 24x24 grid, so there are no image files, they scale with the display (HiDPI) and take
their colour from the active theme. Users can still override any of them with `icons.ui` in branding.json.
"""
from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QIcon, QPainter, QPainterPath, QPen, QPixmap, QPolygonF

NAMES = ("play", "pause", "stop", "prev", "next", "open", "volume", "mute", "fullscreen", "playlist", "slim")


def _poly(*pts):
    return QPolygonF([QPointF(x, y) for x, y in pts])


def _speaker(p):
    p.drawPolygon(_poly((3, 9), (7, 9), (12, 5), (12, 19), (7, 15), (3, 15)))


def _draw(p, name):
    """`p` has the pen/brush set to the icon colour; coordinates are on a 24x24 grid."""
    if name == "play":
        p.drawPolygon(_poly((7, 4), (20, 12), (7, 20)))
    elif name == "pause":
        p.drawRoundedRect(QRectF(6, 4, 4, 16), 1, 1); p.drawRoundedRect(QRectF(14, 4, 4, 16), 1, 1)
    elif name == "stop":
        p.drawRoundedRect(QRectF(6, 6, 12, 12), 2, 2)
    elif name == "prev":
        p.drawRect(QRectF(5, 5, 2.6, 14)); p.drawPolygon(_poly((19, 5), (8.5, 12), (19, 19)))
    elif name == "next":
        p.drawRect(QRectF(16.4, 5, 2.6, 14)); p.drawPolygon(_poly((5, 5), (15.5, 12), (5, 19)))
    elif name == "open":
        p.drawPolygon(_poly((3, 6), (9.5, 6), (11.5, 8.5), (21, 8.5), (21, 19), (3, 19)))
    elif name in ("volume", "mute"):
        _speaker(p)
        p.setBrush(Qt.NoBrush)
        if name == "volume":
            for r in (4, 8):
                path = QPainterPath(); path.arcMoveTo(QRectF(12 - r, 12 - r, 2 * r, 2 * r), 40)
                path.arcTo(QRectF(12 - r, 12 - r, 2 * r, 2 * r), 40, -80); p.drawPath(path)
        else:
            p.drawLine(QPointF(15.5, 9.5), QPointF(21, 15)); p.drawLine(QPointF(21, 9.5), QPointF(15.5, 15))
    elif name == "fullscreen":
        p.setBrush(Qt.NoBrush)
        for (x, y, dx, dy) in ((4, 4, 1, 1), (20, 4, -1, 1), (4, 20, 1, -1), (20, 20, -1, -1)):
            path = QPainterPath(); path.moveTo(x + 6 * dx, y); path.lineTo(x, y); path.lineTo(x, y + 6 * dy); p.drawPath(path)
    elif name == "playlist":
        for y in (6, 11, 16):
            p.drawEllipse(QRectF(3.5, y - 1.2, 2.4, 2.4)); p.drawRoundedRect(QRectF(8, y - 1.2, 13, 2.4), 1, 1)
    elif name == "slim":
        p.setBrush(Qt.NoBrush)
        p.drawRoundedRect(QRectF(3.5, 8.5, 17, 7), 2, 2)
        p.setBrush(p.pen().color()); p.drawEllipse(QRectF(6, 10.9, 2.2, 2.2))


def make(name, color="#c9d3e3", size=20):
    """QIcon for `name` (see NAMES) in `color`; rendered at 2x so it stays sharp on HiDPI screens."""
    scale = 2
    pm = QPixmap(size * scale, size * scale)
    pm.setDevicePixelRatio(scale)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
    p.scale(size / 24.0, size / 24.0)
    c = QColor(color)
    pen = QPen(c, 2.0, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)
    p.setPen(pen); p.setBrush(c)
    _draw(p, name)
    p.end()
    icon = QIcon(pm)
    return icon
