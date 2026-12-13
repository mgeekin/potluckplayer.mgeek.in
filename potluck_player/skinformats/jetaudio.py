# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Prateek Raj Gautam <prateekrajgautam@gmail.com>
"""JetAudio skins (.jsk). Format (reverse-engineered, checked on Default_Gray_v3.jsk, all 1686 bundled files valid):

  .jsk        OLE2 compound file (read with `olefile`) with streams MAIN.JSB, MAIN.JSC, MAIN_W.JSC
  MAIN.JSB    bitmap bundle: u32 version(3) | u32 count | u32 data_offset | `count` entries at 12 + 520*k:
              [u32 size][516-byte UTF-16LE path]; file k starts at data_offset + sum(sizes before k)
  MAIN.JSC    ANSI skin script: <Main Background=... ...> gadgets (Type, Flag, ID, PosX, PosY, Bitmap<N>_<State> ...) </Main>
Magenta (255, 0, 255) is the transparent colour. This loader builds the Main window only."""
import re
import struct
from pathlib import Path

from PySide6.QtGui import QColor, QImage, QPixmap

from .model import AudioSkin, Gadget

# gadget name -> (Player action, args, state binding). Anything not listed is drawn but inert.
ACTIONS = {
    "Play": ("toggle_pause", [], "playstate"), "Stop": ("stop", [], None), "Previous": ("prev", [], None), "Next": ("next", [], None),
    "Rewind": ("seek", [-10], None), "FF": ("seek", [10], None), "Open": ("open_files", [], None), "Eject": ("open_files", [], None),
    "DriveOpen": ("open_folder", [], None), "VolumeMute": ("toggle_mute", [], "mute"), "VolumeDown": ("volume", [-5], None),
    "VolumeUp": ("volume", [5], None), "Close": ("quit", [], None), "Minimize": ("minimize", [], None),
    "AlwaysOnTop": ("toggle_on_top", [], "ontop"), "Menu": ("menu", [], None), "RepeatMode": ("cycle_repeat", [], "repeat"),
    "RandomMode": ("shuffle_toggle", [], "shuffle"), "RepeatAB": ("ab_toggle", [], None), "Preference": ("preferences", [], None),
    "Skin": ("skin_next", [], None), "Playlist": ("show_main_window", [], None), "Album": ("show_main_window", [], None),
    "Control": ("control_box", [], None), "Panel": ("equalizer", [], None),
}
TEXT_BINDS = {"SongTitle": "title", "TrackTime": "time", "TrackTime_Info": "time"}
SLIDER_BINDS = {"Slider": "seek", "Volume": "volume"}


def read_jsk(path):
    """-> {"files": {lowercase/forward/slash path: bytes}, "script": str}"""
    import olefile
    ole = olefile.OleFileIO(str(path))
    try:
        bundle = ole.openstream("MAIN.JSB").read()
        script = ole.openstream("MAIN.JSC").read().decode("latin-1").replace("\r\n", "\n")
    finally:
        ole.close()
    _, count, data_off, _ = struct.unpack("<4I", bundle[:16])
    files, pos = {}, data_off
    for k in range(count):
        base = 12 + 520 * k
        size = struct.unpack("<I", bundle[base:base + 4])[0]
        name = bundle[base + 4:base + 520].decode("utf-16le", "replace").split("\x00")[0]
        files[name.replace("\\", "/").lower()] = bundle[pos:pos + size]
        pos += size
    return {"files": files, "script": script}


def _attrs(block):
    return {k: v.strip().strip('"') for k, v in re.findall(r"(\w+)\s*=\s*([^\n]+)", block)}


def gadgets(script, section="Main"):
    """{name: attrs} for the gadgets of one window section, in script order."""
    m = re.search(rf"<{section}\b.*?\n\t</{section}>", script, re.S)
    out = {}
    for g in re.finditer(r"<([A-Za-z_]\w*)\s*\n((?:\s*\w+\s*=\s*\"?[^\n]*\n)+?)\s*>", m.group(0) if m else ""):
        a = _attrs(g.group(2))
        if "Type" in a:
            out[g.group(1)] = a
    return out


def _color(s, default="#ffffff"):
    m = re.match(r"#?(\d+):(\d+):(\d+)", s or "")
    return "#%02x%02x%02x" % tuple(min(255, int(x)) for x in m.groups()) if m else default


def transparent(img, key=0xFFFF00FF):
    """ARGB copy of `img` where every pixel equal to `key` (default magenta) has alpha 0. Done on the raw pixels because
    QPixmap/QBitmap mask helpers proved to invert the mask on the Qt platforms tested."""
    from array import array
    img = img.convertToFormat(QImage.Format_ARGB32)
    key = (0xFF000000 | (key & 0xFFFFFF))
    px = array("I", bytes(img.constBits()))
    out = array("I", (0 if v == key else v for v in px))
    return QImage(out.tobytes(), img.width(), img.height(), img.width() * 4, QImage.Format_ARGB32).copy()


class _Pix:
    def __init__(self, files, transparent_rgb=(255, 0, 255)):
        self.files, self.key, self.cache = files, QColor(*transparent_rgb).rgb() & 0xFFFFFF, {}

    def __call__(self, path):
        if not path:
            return None
        k = path.replace("\\", "/").lower()
        if k not in self.cache:
            data = self.files.get(k)
            pm = None
            if data:
                img = QImage.fromData(data)
                if not img.isNull():
                    pm = QPixmap.fromImage(transparent(img, self.key))
            self.cache[k] = pm
        return self.cache[k]


def load(path):
    jsk = read_jsk(path)
    script = jsk["script"]
    main = re.search(r"<Main\b(.*?)>\s*\n", script, re.S)
    ma = _attrs(main.group(1)) if main else {}
    desc = _attrs((re.search(r"<Skin_Description\b(.*?)>", script, re.S) or [None, ""])[1])
    pix = _Pix(jsk["files"])
    bg = pix(ma.get("Background"))
    if bg is None:
        raise ValueError("skin has no Main background bitmap")
    gl = []
    for name, a in gadgets(script).items():
        typ = int(a.get("Type", 0))
        x, y = int(a.get("PosX", 0)), int(a.get("PosY", 0))
        if typ == 5:                                 # URL buttons (JetAudio web links): not drawn
            continue
        if typ in (1, 2, 3, 4):
            states = []
            for n in range(max(1, int(a.get("NumState", 1)))):
                st = {s.lower(): pix(a.get(f"Bitmap{n}_{s}")) for s in ("Normal", "Hovered", "Pressed", "Disabled")}
                if st["normal"] is None:
                    continue
                states.append({"normal": st["normal"], "hover": st["hovered"] or st["normal"], "pressed": st["pressed"] or st["normal"],
                               "disabled": st["disabled"] or st["normal"]})
            if not states:
                continue
            act = ACTIONS.get(name) if typ == 1 else None
            first = states[0]["normal"]
            gl.append(Gadget("button" if typ == 1 else "static", name, x, y, first.width(), first.height(), states,
                             act[0] if act else None, list(act[1]) if act else [], act[2] if act else None))
        elif typ in (30, 31, 32) and name in SLIDER_BINDS:
            track, thumb = pix(a.get("Bitmap_Background")), pix(a.get("Bitmap0_Normal"))
            if track is None or thumb is None:
                continue
            st = {"normal": thumb, "hover": pix(a.get("Bitmap0_Hovered")) or thumb, "pressed": pix(a.get("Bitmap0_Pressed")) or thumb}
            gl.append(Gadget("slider", name, x, y, track.width(), track.height(), [st], bind=SLIDER_BINDS[name], track=track,
                             fill=pix(a.get("Bitmap1_Normal")), offset=int(a.get("Offset", 0)), vertical=typ == 32))
        elif typ in (10, 11) and name in TEXT_BINDS:
            gl.append(Gadget("text", name, x, y, int(a.get("DimW", 100)), int(a.get("DimH", 16)), bind=TEXT_BINDS[name],
                             text=dict(font=a.get("Font_Name", ""), size=int(a.get("Font_Size", 10)), bold=a.get("Font_Bold") == "1",
                                       italic=a.get("Font_Italic") == "1", color=_color(a.get("Color_Normal")), hover=_color(a.get("Color_Hovered")),
                                       halign=int(a.get("TextAlignHorz", 0)), valign=int(a.get("TextAlignVert", 1)))))
    spec = None
    if ma.get("SpectrumWindow") == "1":
        spec = (int(ma["SpectrumWindow_X"]), int(ma["SpectrumWindow_Y"]), int(ma["SpectrumWindow_W"]), int(ma["SpectrumWindow_H"]),
                {"dot": _color(ma.get("SpectrumColor_Dot"), "#305a66")})
    name = desc.get("Name_ENU") or Path(path).stem
    return AudioSkin(name=name, size=(bg.width(), bg.height()), background=bg, gadgets=gl, spectrum=spec, source=str(path))
