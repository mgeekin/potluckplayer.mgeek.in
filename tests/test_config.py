# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Prateek Raj Gautam <prateekrajgautam@gmail.com>
"""Config / registry unit tests (no display needed):  pytest tests/test_config.py"""
import json
import sys
from pathlib import Path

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
    QtGui = pytest.importorskip("PySide6.QtGui")           # skipped where PySide6 is not installed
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
    assert keys["Z"] == "speed_reset"
    assert keys["F7"] == "equalizer"


def test_every_default_action_has_an_implementation(tmp_path):
    """Each action bound by default must exist as Player.a_<action>."""
    pytest = __import__("pytest")
    pytest.importorskip("PySide6.QtOpenGLWidgets")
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
    QtGui = pytest.importorskip("PySide6.QtGui")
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
    pytest.importorskip("PySide6.QtOpenGLWidgets")
    try:
        from potluck_player import app  # noqa: PLC0415
    except ImportError as e:
        pytest.skip(str(e))
    assert app.themed("#22c55e")["accent"] == "#22c55e"
    assert app.themed("not a colour")["accent"] == app.DEFAULT_THEME["accent"]
