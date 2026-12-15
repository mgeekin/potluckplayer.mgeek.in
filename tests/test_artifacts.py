# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Prateek Raj Gautam <prateekrajgautam@gmail.com>
"""tools/update_artifacts.py: what CI runs after each build to publish the download links."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
import update_artifacts as ua  # noqa: E402

FILES = ["potluck_player-0.4.0-x86_64.AppImage", "potluck-player_0.4.0_amd64.deb", "potluck_player-0.4.0-linux-x86_64.tar.gz",
         "potluck_player-0.4.0-setup.exe", "potluck_player-0.4.0-x64.msi", "potluck_player-0.4.0-windows-portable.zip", "SHA256SUMS", "notes.txt"]
README = "# x\n<!-- ARTIFACTS:START -->\nold\n<!-- ARTIFACTS:END -->\nafter\n"


def make(tmp_path):
    d = tmp_path / "out" / "nested"
    d.mkdir(parents=True)
    for n in FILES:
        (d / n).write_bytes(b"data " + n.encode())
    (tmp_path / "README.md").write_text(README)
    return tmp_path / "out"


def test_classify():
    assert ua.classify("potluck_player-0.4.0-x86_64.AppImage")[0] == "linux-appimage"
    assert ua.classify("potluck-player_0.4.0_amd64.deb")[:2] == ("linux-deb", "linux")
    assert ua.classify("potluck_player-0.4.0-setup.exe")[0] == "windows-setup"
    assert ua.classify("potluck_player-0.4.0-windows-portable.zip")[0] == "windows-portable"
    assert ua.classify("SHA256SUMS")[0] == "checksums" and ua.classify("notes.txt") is None


def test_writes_json_and_readme_table(tmp_path):
    out = make(tmp_path)
    rc = ua.main([str(out), "--tag", "v0.4.0", "--docs", str(tmp_path / "docs"), "--readme", str(tmp_path / "README.md")])
    assert rc == 0
    d = json.loads((tmp_path / "docs" / "artifacts.json").read_text())
    assert d["schema"] == 1 and d["version"] == "0.4.0" and d["tag"] == "v0.4.0"
    assert [a["id"] for a in d["artifacts"]] == ["linux-appimage", "linux-deb", "linux-tarball", "windows-setup", "windows-msi", "windows-portable", "checksums"]
    a = d["artifacts"][0]
    assert a["url"] == "https://github.com/mgeekin/potluckplayer.mgeek.in/releases/download/v0.4.0/potluck_player-0.4.0-x86_64.AppImage"
    assert len(a["sha256"]) == 64 and a["size"] > 0
    assert d["release_url"].endswith("/releases/tag/v0.4.0") and d["latest_url"].endswith("/releases/latest")
    readme = (tmp_path / "README.md").read_text()
    assert readme.startswith("# x\n") and readme.endswith("after\n") and "\nold\n" not in readme      # the placeholder line is gone
    assert "[Linux AppImage](https://github.com/mgeekin/potluckplayer.mgeek.in/releases/download/v0.4.0/" in readme
    assert "releases/tag/v0.4.0" in readme               # the permanent fallback link is part of the block


def test_readme_without_markers_is_left_alone_and_json_still_written(tmp_path):
    out = make(tmp_path)
    (tmp_path / "README.md").write_text("# no markers here\n")
    ua.main([str(out), "--tag", "nightly", "--docs", str(tmp_path / "docs"), "--readme", str(tmp_path / "README.md"), "--no-hash"])
    assert (tmp_path / "README.md").read_text() == "# no markers here\n"
    d = json.loads((tmp_path / "docs" / "artifacts.json").read_text())
    assert d["tag"] == "nightly" and all(a["sha256"] is None for a in d["artifacts"])


def test_rerun_is_stable(tmp_path):
    out = make(tmp_path)
    args = [str(out), "--tag", "v0.4.0", "--docs", str(tmp_path / "docs"), "--readme", str(tmp_path / "README.md")]
    ua.main(args)
    first = (tmp_path / "README.md").read_text()
    ua.main(args)
    assert (tmp_path / "README.md").read_text() == first    # the README table has no timestamp churn
