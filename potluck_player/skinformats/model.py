# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Prateek Raj Gautam <prateekrajgautam@gmail.com>
"""Format-neutral model of a compact bitmap "audio skin" (JetAudio, Winamp, the built-in Potluck Audio).
Loaders produce an AudioSkin; skinformats.audiowindow.AudioSkinWindow draws it and wires it to the Player."""
from dataclasses import dataclass, field
from typing import Optional

from PySide6.QtGui import QPixmap


@dataclass
class Gadget:
    kind: str                      # "button" | "slider" | "text" | "static" | "digits"
    name: str
    x: int
    y: int
    w: int = 0
    h: int = 0
    states: list = field(default_factory=list)   # logical states: [{"normal": QPixmap, "hover": .., "pressed": .., "disabled": ..}, ...]
    action: Optional[str] = None                 # Player action id run on click (buttons)
    args: list = field(default_factory=list)
    bind: Optional[str] = None                   # buttons: playstate|mute|repeat|shuffle|ontop  sliders: seek|volume  text: title|time|remaining|status
    track: Optional[QPixmap] = None              # slider track / background
    fill: Optional[QPixmap] = None               # slider progress fill (clipped to the value)
    frames: list = field(default_factory=list)   # slider track variants chosen by value (Winamp volume): list of QPixmap
    offset: int = 0
    vertical: bool = False
    text: dict = field(default_factory=dict)    # font, size, bold, italic, color, hover, halign, valign
    digits: list = field(default_factory=list)  # QPixmaps for 0-9, then ':' (digits gadgets)


@dataclass
class AudioSkin:
    name: str
    size: tuple
    background: QPixmap
    gadgets: list
    spectrum: Optional[tuple] = None            # (x, y, w, h, {"dot": "#rrggbb", ...}): drawn as an idle dot grid only
    kind: str = "audio"
    source: str = ""
    drag_height: int = 0                         # top strip (px) that drags the window; 0 = anywhere not on a gadget
