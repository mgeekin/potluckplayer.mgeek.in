# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Prateek Raj Gautam <prateekrajgautam@gmail.com>
"""Read the playlist formats of the PotPlayer configuration: M3U, M3U8, PLS, XSPF, WAX/ASX and DPL (PotPlayer's own).
CUE sheets and MPL are left to mpv / not supported. parse() returns a list of paths or URLs, relative entries resolved."""
import os
import re
import urllib.parse
import xml.etree.ElementTree as ET
from pathlib import Path

EXTS = {"m3u", "m3u8", "pls", "xspf", "wax", "asx", "dpl"}      # parsed here
PASSTHROUGH = {"cue"}                                           # mpv opens these itself
ALL = EXTS | PASSTHROUGH | {"mpl"}


def _resolve(entry, base):
    entry = entry.strip().strip('"')
    if not entry:
        return None
    if "://" in entry:
        if entry.startswith("file://"):
            return urllib.parse.unquote(urllib.parse.urlparse(entry).path)
        return entry
    entry = entry.replace("\\", "/") if not re.match(r"^[A-Za-z]:[\\/]", entry) else entry
    return entry if os.path.isabs(entry) else str((base / entry).resolve())


def parse(path):
    p = Path(path)
    ext = p.suffix.lower().lstrip(".")
    text = p.read_text(encoding="utf-8-sig", errors="replace")
    base = p.parent
    out = []
    if ext in ("m3u", "m3u8"):
        out = [_resolve(l, base) for l in text.splitlines() if l.strip() and not l.lstrip().startswith("#")]
    elif ext == "pls":
        out = [_resolve(m.group(1), base) for m in re.finditer(r"(?im)^\s*File\d+\s*=\s*(.+?)\s*$", text)]
    elif ext == "dpl":      # DAUMPLAYLIST: lines like  1*file*C:\music\a.mp3  (also 1*title*..., 1*duration*...)
        out = [_resolve(m.group(1), base) for m in re.finditer(r"(?m)^\d+\*file\*(.+?)\s*$", text)]
    elif ext in ("xspf", "wax", "asx"):
        try:
            root = ET.fromstring(text)
        except ET.ParseError:
            return []
        for el in root.iter():
            tag = el.tag.split("}")[-1].lower()
            if ext == "xspf" and tag == "location" and el.text:
                out.append(_resolve(el.text, base))
            elif ext != "xspf" and tag == "ref":
                href = next((v for k, v in el.attrib.items() if k.lower() == "href"), None)
                if href:
                    out.append(_resolve(href, base))
    return [x for x in out if x]
