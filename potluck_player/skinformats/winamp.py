# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Prateek Raj Gautam <prateekrajgautam@gmail.com>
"""Winamp classic skins (.wsz = zip of BMPs). Main window only (275x116), the fixed classic layout:
main.bmp background; titlebar.bmp (bar at x=27, minimize 9,0, close 18,0, pressed +9); cbuttons.bmp (prev/play/pause/stop/next at
x=0,23,46,69,92 w23/22 h18, eject 114 w22 h16, pressed +18); numbers.bmp (9x13 digits); posbar.bmp (248x10 track at 0, thumb 29x10 at
248, pressed 278); volume.bmp (68x13 frames every 15 px, 28 of them; thumb 14x11 at 15,422, pressed 0,422); shufrep.bmp (repeat 0,0 w28 h15,
shuffle 28,0 w47 h15; pressed +15, selected +30). Layout positions and sprite sheets follow the published classic-skin format.
NOT yet tested against a real skin (none was available): the generated test skin in tests/ covers the loader logic only."""
import io
import zipfile
from pathlib import Path

from PySide6.QtGui import QImage, QPixmap

from .jetaudio import transparent
from .model import AudioSkin, Gadget


def _files(path):
    z = zipfile.ZipFile(path)
    return {Path(n).name.lower(): z.read(n) for n in z.namelist() if not n.endswith("/")}


def load(path):
    files = _files(path)
    if "main.bmp" not in files:
        raise ValueError("not a Winamp classic skin (no main.bmp)")

    def sheet(name):
        data = files.get(name)
        if not data:
            return None
        img = QImage.fromData(data)
        return None if img.isNull() else QPixmap.fromImage(transparent(img))

    def crop(pm, x, y, w, h):
        return pm.copy(x, y, w, h) if pm is not None and pm.width() >= x + w and pm.height() >= y + h else None

    bg = QPixmap.fromImage(QImage.fromData(files["main.bmp"]))
    gl = []
    tb, cb, nums, pos, vol, sr = (sheet(n) for n in ("titlebar.bmp", "cbuttons.bmp", "numbers.bmp", "posbar.bmp", "volume.bmp", "shufrep.bmp"))

    def button(name, sheet_, x, y, w, h, at, action, args=(), bind=None, sel=None):
        n, p = crop(sheet_, x, y, w, h), crop(sheet_, x, y + (h if sheet_ is not tb else 9), w, h)
        if n is None:
            return
        states = [{"normal": n, "hover": n, "pressed": p or n, "disabled": n}]
        if sel:                                    # a "selected" row for toggles (repeat, shuffle)
            s, sp = crop(sheet_, x, y + 2 * h, w, h), crop(sheet_, x, y + 3 * h, w, h)
            if s is not None:
                states.append({"normal": s, "hover": s, "pressed": sp or s, "disabled": s})
        gl.append(Gadget("button", name, at[0], at[1], w, h, states, action, list(args), bind))

    if tb is not None:
        bar = crop(tb, 27, 0, 275, 14)
        if bar is not None:
            gl.append(Gadget("static", "TitleBar", 0, 0, 275, 14, [{"normal": bar, "hover": bar, "pressed": bar, "disabled": bar}]))
        button("Minimize", tb, 9, 0, 9, 9, (244, 3), "minimize")
        button("Close", tb, 18, 0, 9, 9, (264, 3), "quit")
    if cb is not None:
        for name, x, w, at, act, bind in (("Previous", 0, 23, (16, 88), "prev", None), ("Play", 23, 23, (39, 88), "toggle_pause", None),
                                          ("Pause", 46, 23, (62, 88), "toggle_pause", None), ("Stop", 69, 23, (85, 88), "stop", None),
                                          ("Next", 92, 22, (108, 88), "next", None)):
            button(name, cb, x, 0, w, 18, at, act, bind=bind)
        button("Eject", cb, 114, 0, 22, 16, (136, 89), "open_files")
    if sr is not None:
        button("Repeat", sr, 0, 0, 28, 15, (210, 89), "cycle_repeat", bind="repeat", sel=True)
        button("Shuffle", sr, 28, 0, 47, 15, (164, 89), "shuffle_toggle", bind="shuffle", sel=True)
    if nums is not None:
        digits = [crop(nums, 9 * d, 0, 9, 13) for d in range(10)]
        if all(d is not None for d in digits):
            gl.append(Gadget("digits", "Time", 48, 26, 9 * 5, 13, digits=digits + [crop(nums, 9 * 10, 0, 5, 13) or digits[0]]))
    if pos is not None:
        track, th, thp = crop(pos, 0, 0, 248, 10), crop(pos, 248, 0, 29, 10), crop(pos, 278, 0, 29, 10)
        if track is not None and th is not None:
            gl.append(Gadget("slider", "Position", 16, 72, 248, 10, [{"normal": th, "hover": th, "pressed": thp or th}], bind="seek", track=track))
    if vol is not None:
        frames = [crop(vol, 0, 15 * i, 68, 13) for i in range(28)]
        th, thp = crop(vol, 15, 422, 14, 11), crop(vol, 0, 422, 14, 11)
        if all(f is not None for f in frames) and th is not None:
            gl.append(Gadget("slider", "Volume", 107, 57, 68, 13, [{"normal": th, "hover": th, "pressed": thp or th}], bind="volume",
                             track=frames[0], frames=frames))
    gl.append(Gadget("text", "Title", 111, 24, 154, 13, bind="title",
                     text=dict(font="", size=9, bold=False, italic=False, color="#00e000", hover="#80ff80", halign=0, valign=1)))
    return AudioSkin(name=Path(path).stem, size=(bg.width(), bg.height()), background=bg, gadgets=gl, source=str(path), drag_height=14)
