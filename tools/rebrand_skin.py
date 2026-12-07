#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Prateek Raj Gautam <prateekrajgautam@gmail.com>
"""Make a re-branded copy of a PotPlayer skin (.dsf): new logo button, new splash image, new colour theme (violet by default).

    python tools/rebrand_skin.py SRC.dsf [-o OUT.dsf] [--name Violet] [--accent "#8b5cf6"] [--hue DEG]
                                 [--logo potluck_player/assets/icon.svg] [--text ""] [--title "My Player"]
                                 [--tagline "..."] [--no-recolor]

What changes (everything else in the skin is copied byte for byte):
  * the "daum" logo button in the title bar (30x16 sprite, 3 states, at Main.png 0,58) -> your logo (--logo)
  * Logo.bmp / Prepare.bmp (400x300 splash images) -> a splash with your logo, --title and --tagline
  * the colour theme: saturated blue/cyan pixels of every PNG are remapped to --accent (default violet #8b5cf6);
    --hue N rotates all saturated pixels by N degrees instead, --no-recolor keeps the original colours
  * a note file REBRANDED.txt is added so the derivative is recognisable as such

LEGAL: this is a derivative of the skin author's artwork. Do it for your own copy. Redistributing the result (releases,
nixpkgs, a GitHub repo) needs the skin author's permission. This repository therefore never contains .dsf files.
Needs PySide6 and Pillow.
"""
import argparse
import io
import os
import sys
import zipfile
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PIL import Image                                               # noqa: E402
from PySide6.QtCore import QRectF, Qt                               # noqa: E402
from PySide6.QtGui import QColor, QFont, QGuiApplication, QImage, QLinearGradient, QPainter  # noqa: E402
from PySide6.QtSvg import QSvgRenderer                              # noqa: E402

LOGO_XY, LOGO_W, LOGO_H, LOGO_STATES = (0, 58), 30, 16, 3           # BlackBoxVFD: "Options" button showing the Daum logo
SPLASH = (400, 300)


def qimage_to_pil(img):
    img = img.convertToFormat(QImage.Format_RGBA8888)
    return Image.frombytes("RGBA", (img.width(), img.height()), bytes(img.constBits())).copy()


def render_svg(svg, w, h):
    img = QImage(w, h, QImage.Format_ARGB32)
    img.fill(Qt.transparent)
    p = QPainter(img)
    p.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform)
    QSvgRenderer(str(svg)).render(p, QRectF(0, 0, w, h))
    p.end()
    return img


def logo_sprite(svg, text):
    """3 states side by side: normal, hover (brighter + glow), pressed (1 px down, dimmer)."""
    img = QImage(LOGO_W * LOGO_STATES, LOGO_H, QImage.Format_ARGB32)
    img.fill(Qt.transparent)
    p = QPainter(img)
    p.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform | QPainter.TextAntialiasing)
    mark = render_svg(svg, 14, 14)
    for i in range(LOGO_STATES):
        x0 = i * LOGO_W
        if i == 1:
            p.setBrush(QColor(139, 92, 246, 80)); p.setPen(Qt.NoPen); p.drawRoundedRect(QRectF(x0 + 1, 0, LOGO_W - 2, LOGO_H), 3, 3)
        p.setOpacity(0.78 if i == 2 else 1.0)
        dy = 1 if i == 2 else 0
        if text:
            p.drawImage(x0 + 2, 1 + dy, mark)
            f = QFont("DejaVu Sans", 1); f.setPixelSize(8); f.setBold(True); p.setFont(f)
            p.setPen(QColor(196, 181, 253)); p.drawText(QRectF(x0 + 17, dy, LOGO_W - 18, LOGO_H), Qt.AlignVCenter | Qt.AlignLeft, text[:3].upper())
        else:
            p.drawImage(x0 + (LOGO_W - 14) // 2, 1 + dy, mark)
    p.end()
    return qimage_to_pil(img)


def splash(svg, title, tagline):
    w, h = SPLASH
    img = QImage(w, h, QImage.Format_RGB32)
    p = QPainter(img)
    p.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform | QPainter.TextAntialiasing)
    g = QLinearGradient(0, 0, 0, h); g.setColorAt(0, QColor("#1b1e27")); g.setColorAt(1, QColor("#050608"))
    p.fillRect(0, 0, w, h, g)
    p.drawImage(QRectF((w - 128) / 2, 44, 128, 128), render_svg(svg, 128, 128))
    f = QFont("DejaVu Sans"); f.setPixelSize(26); f.setBold(True); p.setFont(f); p.setPen(QColor("#a78bfa"))
    p.drawText(QRectF(0, 188, w, 36), Qt.AlignCenter, title)
    f = QFont("DejaVu Sans"); f.setPixelSize(12); p.setFont(f); p.setPen(QColor("#9aa1b2"))
    p.drawText(QRectF(20, 228, w - 40, 40), Qt.AlignHCenter | Qt.TextWordWrap, tagline)
    p.end()
    return qimage_to_pil(img).convert("RGB")


AMBER_MAP = [165.0, 255.0, 252.0, 276.0]    # source hue range (blue/cyan/indigo) -> target range in degrees (set from --accent)


def hue_shift(im, degrees=None):
    """Recolour saturated pixels only: greys, blacks and whites (frame, text) stay as they are.
    degrees=None remaps blue/cyan hues to the --accent hue (keeps their relative order); a number rotates every hue by that much."""
    rgba = im.convert("RGBA")
    alpha = rgba.getchannel("A")
    h, s, v = rgba.convert("RGB").convert("HSV").split()
    if degrees is None:
        lo, hi, dlo, dhi = AMBER_MAP

        def remap(x):
            d = x * 360 / 256
            return round((dlo + (d - lo) * (dhi - dlo) / (hi - lo)) * 256 / 360) % 256 if lo <= d <= hi else x
        h2 = h.point(remap)
    else:
        k = round(degrees / 360 * 256)
        h2 = h.point(lambda x: (x + k) % 256)
    mask = s.point(lambda x: 255 if x > 28 else 0)
    out = Image.merge("HSV", (Image.composite(h2, h, mask), s, v)).convert("RGB").convert("RGBA")
    out.putalpha(alpha)
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("src"); ap.add_argument("-o", "--out")
    ap.add_argument("--name", default="Violet", help="suffix of the new skin name (default: Violet)")
    ap.add_argument("--accent", default="#8b5cf6", help="target accent colour for the recolour (default violet)")
    ap.add_argument("--hue", type=float, default=None, help="rotate all saturated hues by this many degrees (default: blue/cyan -> --accent hue remap)")
    ap.add_argument("--no-recolor", action="store_true")
    ap.add_argument("--logo", default=str(Path(__file__).resolve().parent.parent / "potluck_player" / "assets" / "icon.svg"))
    ap.add_argument("--text", default="", help="up to 3 letters shown beside the logo mark")
    ap.add_argument("--title", default="Potluck Player"); ap.add_argument("--tagline", default="A skinnable media player inspired by KMPlayer and Daum PotPlayer")
    a = ap.parse_args()
    src = Path(a.src)
    out = Path(a.out) if a.out else src.with_name(f"{src.stem}_{a.name}.dsf")
    QGuiApplication([])

    zin = zipfile.ZipFile(src)
    degrees = a.hue
    t = QColor(a.accent).hueF() * 360
    AMBER_MAP[2], AMBER_MAP[3] = t - 12, t + 12
    entries = {}
    for info in zin.infolist():
        data = zin.read(info.filename)
        low = info.filename.lower()
        if low.endswith(".png") and not a.no_recolor:
            im = hue_shift(Image.open(io.BytesIO(data)), degrees)
            if info.filename == "Main.png":
                sprite = logo_sprite(a.logo, a.text)
                im.paste(Image.new("RGBA", (LOGO_W * LOGO_STATES, LOGO_H), (0, 0, 0, 0)), LOGO_XY)
                im.alpha_composite(sprite, LOGO_XY)
            buf = io.BytesIO(); im.save(buf, "PNG", optimize=True); data = buf.getvalue()
        elif info.filename == "Main.png":            # logo only
            im = Image.open(io.BytesIO(data)).convert("RGBA")
            im.paste(Image.new("RGBA", (LOGO_W * LOGO_STATES, LOGO_H), (0, 0, 0, 0)), LOGO_XY)
            im.alpha_composite(logo_sprite(a.logo, a.text), LOGO_XY)
            buf = io.BytesIO(); im.save(buf, "PNG", optimize=True); data = buf.getvalue()
        elif low in ("logo.bmp", "prepare.bmp"):
            buf = io.BytesIO(); splash(a.logo, a.title, a.tagline).save(buf, "BMP"); data = buf.getvalue()
        entries[info.filename] = data
    entries["REBRANDED.txt"] = (
        f"Re-branded copy of '{src.name}' made with tools/rebrand_skin.py.\n"
        "Logo button, splash images and colours were changed; all layout and the remaining artwork are the original\n"
        "skin author's work and remain under that author's terms.\n").encode()
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for name, data in entries.items():
            z.writestr(name, data)
    print(f"wrote {out}  (colours {'unchanged' if a.no_recolor else ('accent remap' if degrees is None else f'rotated {degrees:+.0f} deg')}, logo {a.logo})")


if __name__ == "__main__":
    sys.exit(main())
