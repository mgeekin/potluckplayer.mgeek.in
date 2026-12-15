#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Prateek Raj Gautam <prateekrajgautam@gmail.com>
"""Record where the files of a build can be downloaded: writes docs/artifacts.json (the website shows these as buttons) and the
download table in README.md (between the ARTIFACTS markers). CI runs it after every build that publishes a GitHub release.

    python tools/update_artifacts.py DIR --tag v0.4.0 [--repo mgeekin/potluckplayer.mgeek.in] [--docs docs] [--readme README.md]

DIR holds the built files (searched recursively). URLs point at the release assets:
    https://github.com/<repo>/releases/download/<tag>/<file>
The README table is optional: if README.md has no markers (or cannot be written) only artifacts.json changes, and README keeps its
permanent link to the latest release. The website falls back to the same release page when artifacts.json is empty or unreachable."""
import argparse
import hashlib
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import quote

DEFAULT_REPO = "mgeekin/potluckplayer.mgeek.in"
START, END = "<!-- ARTIFACTS:START -->", "<!-- ARTIFACTS:END -->"
# (id, platform, label, regex on the file name); first match wins
KINDS = [
    ("linux-appimage", "linux", "Linux AppImage", r"\.AppImage$"),
    ("linux-deb", "linux", "Debian / Ubuntu (.deb)", r"\.deb$"),
    ("linux-tarball", "linux", "Linux tarball (.tar.gz)", r"\.tar\.gz$"),
    ("windows-setup", "windows", "Windows installer", r"-setup\.exe$"),
    ("windows-msi", "windows", "Windows MSI", r"\.msi$"),
    ("windows-portable", "windows", "Windows portable (.zip)", r"windows-portable\.zip$"),
    ("macos-dmg", "macos", "macOS (.dmg)", r"\.dmg$"),
    ("checksums", "all", "SHA-256 checksums", r"^SHA256SUMS$"),
]
ORDER = {k[0]: i for i, k in enumerate(KINDS)}


def classify(name):
    for kid, platform, label, rx in KINDS:
        if re.search(rx, name):
            return kid, platform, label
    return None


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def collect(directory, repo, tag, hashes=True):
    out = []
    for f in sorted(Path(directory).rglob("*")):
        if not f.is_file():
            continue
        c = classify(f.name)
        if not c:
            continue
        kid, platform, label = c
        out.append({"id": kid, "platform": platform, "label": label, "file": f.name, "size": f.stat().st_size,
                    "sha256": sha256(f) if hashes and kid != "checksums" else None,
                    "url": f"https://github.com/{repo}/releases/download/{tag}/{quote(f.name)}"})
    return sorted(out, key=lambda a: (ORDER[a["id"]], a["file"]))


def version_from(files, tag):
    m = re.search(r"(\d+\.\d+\.\d+)", " ".join(a["file"] for a in files))
    return m.group(1) if m else tag.lstrip("v")


def readme_block(data):
    rel = data["release_url"]
    lines = [f"Latest build: **{data['version']}** (`{data['tag']}`, {data['updated'][:10]}). "
             f"Not listed here, or the table looks old? Use the **[release page]({rel})** or "
             f"**[all releases]({data['releases_url']})**.", "", "| Platform | Download | Size |", "|---|---|---|"]
    for a in data["artifacts"]:
        mb = f"{a['size'] / 1048576:.1f} MB" if a["size"] >= 1048576 else f"{max(1, a['size'] // 1024)} KB"
        lines.append(f"| {a['platform'].capitalize()} | [{a['label']}]({a['url']}) | {mb} |")
    if not data["artifacts"]:
        lines.append("| | no files published yet: see the release page | |")
    return "\n".join(lines)


def update_readme(path, block):
    p = Path(path)
    if not p.exists():
        return False
    s = p.read_text(encoding="utf-8")
    if START not in s or END not in s:
        return False
    new = re.sub(re.escape(START) + r".*?" + re.escape(END), lambda m: f"{START}\n{block}\n{END}", s, flags=re.S)
    if new != s:
        p.write_text(new, encoding="utf-8")
    return True


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("dir"); ap.add_argument("--tag", required=True)
    ap.add_argument("--repo", default=DEFAULT_REPO)
    ap.add_argument("--docs", default="docs"); ap.add_argument("--readme", default="README.md")
    ap.add_argument("--no-hash", action="store_true")
    a = ap.parse_args(argv)
    files = collect(a.dir, a.repo, a.tag, hashes=not a.no_hash)
    base = f"https://github.com/{a.repo}/releases"
    data = {"schema": 1, "version": version_from(files, a.tag), "tag": a.tag, "updated": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "release_url": f"{base}/tag/{a.tag}", "releases_url": base, "latest_url": f"{base}/latest", "artifacts": files}
    out = Path(a.docs) / "artifacts.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    ok = update_readme(a.readme, readme_block(data))
    print(f"wrote {out} ({len(files)} files, tag {a.tag}); README table {'updated' if ok else 'NOT updated (no markers or no file): the release link stays'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
