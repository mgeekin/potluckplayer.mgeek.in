# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Prateek Raj Gautam <prateekrajgautam@gmail.com>
"""Config / registry unit tests (no display needed):  pytest tests/test_config.py"""
import json
import sys
from pathlib import Path


def _need(module):
    """Import a module or skip the test. A bare CI runner can have PySide6 installed but lack a system library such as libEGL; that raises
    ImportError (not just ModuleNotFoundError), which pytest.importorskip does not turn into a skip."""
    import importlib
    try:
        return importlib.import_module(module)
    except (ImportError, OSError) as e:
        __import__("pytest").skip(f"{module} cannot be imported here: {e}")

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from potluck_player import actions, config


def cfg(tmp_path, **files):
    for name, data in files.items():
        (tmp_path / f"{name}.json").write_text(json.dumps(data))
    return config.Config(str(tmp_path))


def test_defaults_clean(tmp_path):
    c = cfg(tmp_path)
    assert c.errors == [] and len(c.hotkeys) > 50 and c.app_name == "Potluck Player"
    assert Path(c.icon_path("app")).is_file()


def test_user_rebind_and_unbind(tmp_path):
    c = cfg(tmp_path, hotkeys={"schema": 1, "bindings": [
        {"action": "toggle_pause", "keys": ["K"]}, {"action": "toggle_eq", "keys": []}]})
    keys = {b["action"]: b["keys"] for b in c.hotkeys}
    assert keys["toggle_pause"] == ["K"] and "toggle_eq" not in keys


def test_same_action_different_args_are_separate(tmp_path):
    c = cfg(tmp_path)
    seeks = [b for b in c.hotkeys if b["action"] == "seek"]
    assert {tuple(b["args"]) for b in seeks} == {(-5,), (5,), (-30,), (30,)}


def test_validation_errors(tmp_path):
    c = cfg(tmp_path, hotkeys={"schema": 1, "bindings": [
        {"action": "nope", "keys": ["F9"]}, {"action": "seek", "args": ["x"], "keys": ["F8"]},
        {"action": "seek", "keys": ["F8"]}]})
    assert len(c.errors) == 3


def test_bad_json_reports_line(tmp_path):
    (tmp_path / "hotkeys.json").write_text('{\n "schema": 1,\n "bindings": [,]\n}')
    c = config.Config(str(tmp_path))
    assert any("hotkeys.json:3" in e for e in c.errors)


def test_branding_override_and_relative_icon(tmp_path):
    (tmp_path / "my.svg").write_text("<svg xmlns='http://www.w3.org/2000/svg'/>")
    c = cfg(tmp_path, branding={"schema": 1, "app_name": "Foo", "window_title_format": "{app_name}: {title}",
                                "icons": {"app": "my.svg"}})
    assert c.app_name == "Foo" and c.title_for("x") == "Foo: x" and c.icon_path("app") == str(tmp_path / "my.svg")


def test_macros(tmp_path):
    c = cfg(tmp_path, commands={"schema": 1, "macros": {"jump90": [{"action": "seek", "args": [90]}]}},
            hotkeys={"schema": 1, "bindings": [{"action": "jump90", "keys": ["F9"]}]})
    assert c.errors == [] and any(b["action"] == "jump90" for b in c.hotkeys)


def test_every_default_action_exists_on_player():
    actions.set_macros({})
    src = (Path(__file__).resolve().parent.parent / "potluck_player" / "app.py").read_text()
    missing = [a for a in actions.ids() if f"def a_{a}(" not in src and a not in ("preferences",)
               and f"a_{a} =" not in src and f"def a_{a}(" not in src]
    # a few actions are defined as one-liners (def a_x(self): ...) which the pattern above still matches
    assert missing == [], missing


def test_default_hotkeys_have_no_duplicate_keys(tmp_path):
    pytest = __import__("pytest")
    QtGui = _need("PySide6.QtGui")           # skipped where PySide6 is not installed
    QKeySequence = QtGui.QKeySequence
    seen = {}
    for b in cfg(tmp_path).hotkeys:
        assert actions.known(b["action"]), b["action"]
        for k in b["keys"]:
            ks = QKeySequence(k).toString()
            assert ks, f"unparseable key {k!r}"
            assert ks not in seen, f"{k!r} is bound to both {seen[ks]} and {b['action']}"
            seen[ks] = b["action"]


def test_packaged_desktop_file_is_in_sync():
    """The Nix package installs packaging/linux/potluck_player.desktop; regenerate with tools/gen_desktop.py."""
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
    import gen_desktop  # noqa: PLC0415
    f = Path(__file__).resolve().parent.parent / "packaging" / "linux" / "potluck_player.desktop"
    assert f.read_text(encoding="utf-8") == gen_desktop.render(), "run: python tools/gen_desktop.py"


def test_potplayer_picture_and_speed_reset_keys(tmp_path):
    """Q resets brightness/contrast/saturation/gamma/hue (as in PotPlayer); speed reset moved to Z; F7 opens the equalizer."""
    keys = {}
    for b in cfg(tmp_path).hotkeys:
        for k in b["keys"]:
            keys[k] = b["action"]
    assert keys["Q"] == "image_reset"
    assert keys["Z"] == "speed_toggle"            # Z: back to 1x and again to the previous speed
    assert keys["M"] == "toggle_mute"
    assert keys["Delete"] == "delete_file" and keys["Shift+Delete"] == "delete_file_permanent"
    assert keys["F7"] == "equalizer"


def test_every_default_action_has_an_implementation(tmp_path):
    """Each action bound by default must exist as Player.a_<action>."""
    pytest = __import__("pytest")
    _need("PySide6.QtOpenGLWidgets")
    try:
        from potluck_player import app  # noqa: PLC0415
    except ImportError as e:                                  # e.g. libGL missing on a bare CI box
        pytest.skip(str(e))
    missing = [b["action"] for b in cfg(tmp_path).hotkeys if not hasattr(app.Player, "a_" + b["action"])]
    assert not missing, missing


def test_builtin_skin_is_original_and_follows_the_accent(tmp_path):
    """Potluck VFD is generated in code: it must satisfy the skin loader and take its colours from the chosen accent."""
    import os
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    pytest = __import__("pytest")
    QtGui = _need("PySide6.QtGui")
    QtGui.QGuiApplication.instance() or QtGui.QGuiApplication([])
    from potluck_player import defaultskin, dsfskin  # noqa: PLC0415
    for accent in ("#8b5cf6", "#14b8a6", "#ef4444"):
        f = tmp_path / "skin.dsf"
        f.write_bytes(defaultskin.build(accent))
        sk = dsfskin.Skin(f)
        assert sk.plist_open is not None and sk.plist_close is not None
        assert sk.theme()["accent"].lower() == accent
        assert dsfskin.AdvBar.HEIGHT == 71 and sk.bar_node.i("Height") == 71
    assert defaultskin.DEFAULT_ACCENT == "#8b5cf6"          # violet is the default accent


def test_accent_theme_for_the_plain_look():
    pytest = __import__("pytest")
    _need("PySide6.QtOpenGLWidgets")
    try:
        from potluck_player import app  # noqa: PLC0415
    except ImportError as e:
        pytest.skip(str(e))
    assert app.themed("#22c55e")["accent"] == "#22c55e"
    assert app.themed("not a colour")["accent"] == app.DEFAULT_THEME["accent"]


def test_potplayer_derived_defaults(tmp_path):
    c = cfg(tmp_path)
    assert c.settings["audio"]["volume"] == 55
    assert (c.settings["window"]["width"], c.settings["window"]["height"]) == (1059, 642)
    assert c.settings["window"]["always_on_top"] is False and c.settings["updates"]["check"] is False
    g = c.assoc["groups"]
    assert {"flac", "opus", "wv", "ape", "dsf"} <= set(g["audio"]["ext"])
    assert {"3gp", "m2ts", "rmvb", "vob", "ogv"} <= set(g["video"]["ext"])
    assert {"cue", "dpl", "m3u8", "pls", "xspf", "wax", "mpl"} <= set(g["playlists"]["ext"])
    assert {"srt", "ass", "smi", "sup", "vtt", "ttml"} <= set(g["subtitles"]["ext"])


def test_playlist_formats(tmp_path):
    from potluck_player import playlists  # noqa: PLC0415
    (tmp_path / "a.mp3").write_text("x"); (tmp_path / "b.mkv").write_text("x")
    cases = {
        "l.m3u8": "#EXTM3U\n#EXTINF:1,a\na.mp3\nb.mkv\nhttp://example.com/s.mp3\n",
        "l.pls": "[playlist]\nFile1=a.mp3\nTitle1=A\nFile2=b.mkv\nNumberOfEntries=2\n",
        "l.dpl": "DAUMPLAYLIST\nplayname=a.mp3\n1*file*a.mp3\n1*title*A\n2*file*b.mkv\n",
        "l.xspf": '<playlist xmlns="http://xspf.org/ns/0/"><trackList><track><location>a.mp3</location></track><track><location>b.mkv</location></track></trackList></playlist>',
        "l.wax": '<asx version="3.0"><entry><ref href="a.mp3"/></entry><entry><ref href="b.mkv"/></entry></asx>',
    }
    for name, body in cases.items():
        f = tmp_path / name
        f.write_text(body)
        got = playlists.parse(f)
        assert [Path(x).name for x in got[:2]] == ["a.mp3", "b.mkv"], (name, got)
    assert playlists.parse(tmp_path / "l.m3u8")[2] == "http://example.com/s.mp3"


# ---------------------------------------------------------------- skin formats (JetAudio, Winamp, built-in audio skin)
def _qapp():
    import os
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    QtGui = _need("PySide6.QtGui")
    return QtGui.QGuiApplication.instance() or QtGui.QGuiApplication([])


def test_jetaudio_script_and_bundle_parsing():
    import struct
    _need("PySide6.QtGui")                      # jetaudio.py imports Qt at module level
    from potluck_player.skinformats import jetaudio  # noqa: PLC0415
    script = ('<SKIN>\n\t<Main\n\t\tBackground = "default\\\\main\\\\back.bmp"\n\t>\n\t\t<s>\n'
              '\t\t\t<Play\n\t\t\t\tType = 1\n\t\t\t\tID = 5202\n\t\t\t\tPosX = 12\n\t\t\t\tPosY = 34\n\t\t\t\tBitmap0_Normal = "default\\\\p.bmp"\n\t\t\t>\n'
              '\t\t\t</Play>\n\t</Main>\n')
    g = jetaudio.gadgets(script)
    assert g["Play"]["PosX"] == "12" and g["Play"]["Type"] == "1"
    assert jetaudio._color("#59:146:194") == "#3b92c2" and jetaudio._color(None, "#010203") == "#010203"
    # bundle layout: header, 520-byte entries, data section
    names, blobs = ["default\\a.bmp", "default\\b.bmp"], [b"BMxx", b"BMyyyy"]
    table = b"".join(struct.pack("<I", len(b)) + n.encode("utf-16le").ljust(516, b"\0") for n, b in zip(names, blobs))
    head = struct.pack("<4I", 3, 2, 12 + len(table), 0) [:12]
    data = head + table + b"".join(blobs)
    import types
    fake = types.SimpleNamespace(OleFileIO=lambda p: types.SimpleNamespace(
        openstream=lambda n: types.SimpleNamespace(read=lambda: data if n == "MAIN.JSB" else script.encode()), close=lambda: None))
    import sys
    sys.modules["olefile"] = fake
    try:
        r = jetaudio.read_jsk("x.jsk")
    finally:
        del sys.modules["olefile"]
    assert r["files"] == {"default/a.bmp": b"BMxx", "default/b.bmp": b"BMyyyy"}


def test_real_jetaudio_skin_if_present():
    import os
    pytest = __import__("pytest")
    path = os.environ.get("JSK_SAMPLE", "/mnt/user-data/uploads/Default_Gray_v3.jsk")
    if not os.path.exists(path):
        pytest.skip("no JetAudio sample skin on this machine (set JSK_SAMPLE)")
    _need("olefile")
    _qapp()
    from potluck_player.skinformats import jetaudio  # noqa: PLC0415
    sk = jetaudio.load(path)
    assert sk.size == (508, 365) and len(sk.gadgets) > 60
    names = {g.name for g in sk.gadgets}
    assert {"Play", "Stop", "Slider", "Volume", "SongTitle"} <= names
    assert next(g for g in sk.gadgets if g.name == "Play").action == "toggle_pause"


def test_winamp_loader_and_audio_skin_and_vlc_message(tmp_path):
    import zipfile
    pytest = __import__("pytest")
    QtGui = _need("PySide6.QtGui")
    _qapp()
    from PySide6.QtCore import QBuffer, QByteArray, QIODevice
    from potluck_player import skinformats  # noqa: PLC0415
    from potluck_player.skinformats import potluckaudio  # noqa: PLC0415

    def bmp(w, h):
        img = QtGui.QImage(w, h, QtGui.QImage.Format_RGB32); img.fill(QtGui.QColor("#335"))
        ba = QByteArray(); b = QBuffer(ba); b.open(QIODevice.WriteOnly); img.save(b, "BMP"); return bytes(ba)
    f = tmp_path / "t.wsz"
    with zipfile.ZipFile(f, "w") as z:
        for name, size in (("main.bmp", (275, 116)), ("cbuttons.bmp", (136, 36)), ("numbers.bmp", (99, 13)), ("posbar.bmp", (307, 10)),
                           ("volume.bmp", (68, 433)), ("titlebar.bmp", (344, 87))):
            z.writestr(name, bmp(*size))
    sk = skinformats.load(f)
    assert sk.size == (275, 116)
    acts = {g.name: g.action for g in sk.gadgets}
    assert acts["Stop"] == "stop" and acts["Previous"] == "prev" and acts["Close"] == "quit"
    assert {g.kind for g in sk.gadgets} >= {"button", "slider", "digits", "text"}
    with zipfile.ZipFile(tmp_path / "bad.wsz", "w") as z:
        z.writestr("readme.txt", "x")
    with pytest.raises(ValueError):
        skinformats.load(tmp_path / "bad.wsz")
    (tmp_path / "x.vlt").write_bytes(b"x")
    with pytest.raises(ValueError, match="VLC"):
        skinformats.load(tmp_path / "x.vlt")
    pa = potluckaudio.build("#14b8a6")
    assert pa.size == (480, 244) and {"Play", "Stop", "Seek", "Volume", "Time"} <= {g.name for g in pa.gadgets}
    bar = potluckaudio.build_bar("#8b5cf6")                         # the JetAudio-style slim bar
    assert bar.size == (560, 58) and {"Previous", "Play", "Stop", "Next", "Title", "Time", "Remaining", "Seek", "Mute", "Volume"} <= {g.name for g in bar.gadgets}
    assert {g.bind for g in bar.gadgets if g.kind == "text"} == {"title", "time", "remaining"}
