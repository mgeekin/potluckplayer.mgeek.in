#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Prateek Raj Gautam <prateekrajgautam@gmail.com>
"""Regenerate packaging/linux/potluck_player.desktop from branding.json + associations.json.

The Nix package installs this file as-is, so it must list the same MIME types as `potluck_player --register-defaults`.
tests/test_config.py fails when the committed file is out of date.   usage: python tools/gen_desktop.py
"""
import sys
from pathlib import Path

root = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(root))
from potluck_player import associations, config  # noqa: E402


def render():
    import tempfile
    with tempfile.TemporaryDirectory() as empty:          # built-in defaults only, never the developer's own config
        cfg = config.Config(empty)
    return associations.desktop_entry(cfg, command=associations.COMMAND)


if __name__ == "__main__":
    out = root / "packaging" / "linux" / "potluck_player.desktop"
    out.write_text(render(), encoding="utf-8")
    print(f"wrote {out}")
