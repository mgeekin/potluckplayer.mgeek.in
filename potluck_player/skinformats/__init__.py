# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Prateek Raj Gautam <prateekrajgautam@gmail.com>
"""Other media players' skin formats, loaded into one format-neutral AudioSkin (model.py).

  .jsk  JetAudio        supported (Main window; verified against Default_Gray_v3.jsk)
  .wsz  Winamp classic  supported (Main window; verified only against a generated skin)
  .vlt  VLC skins2      NOT supported yet (recognised, clear message)
PotPlayer .dsf skins keep their own loader (dsfskin.py); the built-in video skin is defaultskin.py, the built-in audio skin potluckaudio.py."""
from pathlib import Path

AUDIO_SKIN_EXTS = {".jsk", ".wsz"}
RECOGNISED_UNSUPPORTED = {".vlt": "VLC skins (.vlt) are not supported yet"}


def is_audio_skin_file(path):
    return Path(path).suffix.lower() in AUDIO_SKIN_EXTS


def load(path):
    ext = Path(path).suffix.lower()
    if ext == ".jsk":
        from . import jetaudio
        return jetaudio.load(path)
    if ext == ".wsz":
        from . import winamp
        return winamp.load(path)
    raise ValueError(RECOGNISED_UNSUPPORTED.get(ext, f"unknown skin format '{ext}'"))
