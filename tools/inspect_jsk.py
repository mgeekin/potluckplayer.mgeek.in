#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Prateek Raj Gautam <prateekrajgautam@gmail.com>
"""Read a JetAudio skin (.jsk). Format, reverse-engineered from Default_Gray_v3.jsk and checked against all of its 1686 files:

  .jsk          = OLE2 compound file (Microsoft structured storage; read with the pure-Python `olefile`) holding 3 streams
  MAIN.JSB      = bundle of bitmaps:  u32 version(3) | u32 count | u32 data_offset | then `count` entries at 12 + 520*k:
                  [u32 size][516-byte UTF-16LE NUL-padded path, e.g. default\\main\\system\\exit_normal.bmp];
                  file k's bytes start at data_offset + sum(size of entries before k). Every file checked here is a BMP.
  MAIN.JSC      = the skin script, ANSI text ("SKIN 2.0 / 3.0"): <SKIN><Skin_Description/><Main Background=... >
                  <System|Control|Volume|...> gadgets with Type/Flag/ID/PosX/PosY/Bitmap0_Normal|Pressed|Hovered </Main> ...
  MAIN_W.JSC   = the same script in UTF-16LE (wide) form

Usage: python tools/inspect_jsk.py SKIN.jsk [--extract DIR]       Needs: pip install olefile
"""
import re
import struct
import sys
from pathlib import Path


def read_jsk(path):
    import olefile
    ole = olefile.OleFileIO(str(path))
    try:
        bundle = ole.openstream("MAIN.JSB").read()
        script = ole.openstream("MAIN.JSC").read().decode("latin-1").replace("\r\n", "\n")
    finally:
        ole.close()
    ver, count, data_off, _ = struct.unpack("<4I", bundle[:16])
    files, pos = {}, data_off
    for k in range(count):
        base = 12 + 520 * k
        size = struct.unpack("<I", bundle[base:base + 4])[0]
        name = bundle[base + 4:base + 520].decode("utf-16le", "replace").split("\x00")[0]
        files[name.replace("\\", "/").lower()] = bundle[pos:pos + size]
        pos += size
    return {"version": ver, "files": files, "script": script}


def gadgets(script, section="Main"):
    """Gadgets of one window section: {name: {Type, Flag, ID, PosX, PosY, Bitmap0_Normal, ...}} (strings)."""
    m = re.search(rf"<{section}\b.*?\n\t</{section}>", script, re.S)
    body = m.group(0) if m else ""
    out = {}
    for g in re.finditer(r"<([A-Za-z_]\w*)\s*\n((?:\s*\w+\s*=\s*\"?[^\n]*\n)+?)\s*>", body):
        attrs = dict((k, v.strip().strip('"')) for k, v in re.findall(r"(\w+)\s*=\s*([^\n]+)", g.group(2)))
        if "Type" in attrs:
            out[g.group(1)] = attrs
    return out


def main(argv):
    if len(argv) < 2:
        return print(__doc__)
    jsk = read_jsk(argv[1])
    main_attrs = dict(re.findall(r"(\w+)\s*=\s*\"?([^\n\"]*)\"?", re.search(r"<Main\b(.*?)>\s*\n", jsk["script"], re.S).group(1)))
    print(f"{len(jsk['files'])} files; Main background: {main_attrs.get('Background')}")
    g = gadgets(jsk["script"])
    print(f"{len(g)} gadgets in <Main>:")
    for name, a in g.items():
        print(f"  {name:<18} type={a.get('Type'):<3} id={a.get('ID', ''):<5} at ({a.get('PosX', '?')},{a.get('PosY', '?')})  {a.get('Bitmap0_Normal', '')}")
    if "--extract" in argv:
        out = Path(argv[argv.index("--extract") + 1])
        for name, data in jsk["files"].items():
            (out / name).parent.mkdir(parents=True, exist_ok=True)
            (out / name).write_bytes(data)
        (out / "MAIN.JSC.txt").write_text(jsk["script"], encoding="utf-8")
        print("extracted to", out)


if __name__ == "__main__":
    main(sys.argv)
