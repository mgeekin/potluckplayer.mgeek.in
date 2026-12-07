# Name, tagline and story

*Status: **Potluck Player** was chosen on 2 Dec 2026 and applied (package `potluck_player`, command `potluck_player`, display name in `branding.json`, GitHub repository `potluck-player`). Sections 1 to 3 keep the reasoning; section 4 is the checklist that was followed.*

## 1. Name options

Checked on 1 Dec 2026: PyPI (exact project name), nixpkgs (`pkgs/by-name` and the top-level attribute sets), GitHub repository names (search API). "0" means no repository with that name; small unrelated hobby repos are noted. This is a quick screen, not a trademark search: search the name yourself before you commit to it.

| # | Name | Tagline | Why it fits | Slug | Collisions found |
|---|---|---|---|---|---|
| 1 | **Potluck Player** (recommended) | *Bring your own skin.* | A potluck is where everyone brings a dish: here everyone brings a skin. A friendly nod to "Pot" without using the PotPlayer trademark | `potluck-player` | GitHub 0, PyPI free, nixpkgs free. **Do not** use bare `potluck`: a PyPI CLI tool already has it |
| 2 | **Ember Player** | *The classic skinnable player, rekindled.* | VFD-glow look (the project chose violet instead) | `emberplayer` | GitHub 0 for `emberplayer` (27 small Ember.js repos for `ember-player`), PyPI free, nixpkgs free |
| 3 | **Skinwave** | *Every skin, every OS.* | Says what it is (skins) and what it does (media) | `skinwave-player` | GitHub 0 for `skinwave-player` (4 unrelated tiny repos for `skinwave`), PyPI free, nixpkgs free |
| 4 | **Chitrapat** | *Fire up any skin.* | Hindi for "film / picture"; a personal, memorable name | `chitrapat-player` | GitHub 0 for `chitrapat-player` (19 tiny repos for `chitrapat`), PyPI free, nixpkgs free |
| 5 | **Dhun Player** | *Your tune, your skin.* | Hindi for "tune"; short | `dhun-player` | GitHub: 18 music-player repos use `dhun-player`: crowded, weakest option |

**Recommendation: Potluck Player.** Short, easy to say, searchable, memorable, and the pun explains the headline feature.

Short descriptions (GitHub "About" / package description):

- *Potluck Player: a skinnable media player for Linux, Windows and macOS, inspired by KMPlayer and Daum PotPlayer. Bring your own skin.*
- Topics: `media-player` `mpv` `libmpv` `pyside6` `qt6` `potplayer` `kmplayer` `skins` `nixos` `appimage`

Naming rules we follow: do not put "PotPlayer", "Daum", "Kakao" or "KMPlayer" in the product name (trademarks of their owners); mention them only descriptively ("inspired by ...") with the disclaimer *not affiliated with Kakao/Daum or the KMPlayer owners*.

## 2. Why this exists (README story)

> I loved Daum PotPlayer on Windows. When I moved to Linux I kept missing it: its keyboard-driven workflow, its skins and
> the "advanced control" bar are not available on Linux or macOS. So I decided to build the app I was missing, for every
> operating system, on top of mpv. It reads the original Daum PotPlayer skins (`.dsf`), so the look many of us grew up with
> works everywhere, and it is free software so anyone can fix, extend and share it.
>
> *Prateek Raj Gautam, author and maintainer*

## 3. License

**GPL-3.0-or-later** (file `LICENSE`, SPDX identifier in every source file, `license` in `pyproject.toml`, `lib.licenses.gpl3Plus` in the Nix files).

Why this one:

- The binaries we ship bundle **libmpv**, and the usual libmpv builds are GPL (the Windows build used by `build-windows.ps1` is GPL; Linux bundles are built from the distro's package). A distribution that includes GPL code has to be offered under the GPL anyway, so using it for our own code keeps the whole thing consistent.
- **PySide6 / Qt** are LGPL-3.0, **python-mpv** is GPL/LGPL: all compatible with GPL-3.0-or-later.
- nixpkgs accepts it (`lib.licenses.gpl3Plus`) and Debian/Fedora packagers know it.
- Forks and derived skins' tools stay open.

If you would rather use a permissive license for your own code (MIT, Apache-2.0), that is legally possible, but every binary release that bundles GPL libmpv still has to be distributed under the GPL. This is a summary, not legal advice. Third-party components and their licenses: [THIRD_PARTY.md](THIRD_PARTY.md).

Author and maintainer: **Prateek Raj Gautam** <prateekrajgautam@gmail.com> (Copyright (C) 2026).

## 4. Rename checklist (once a name is chosen)

```bash
# Display name, tagline, window title, About box, installer/launcher names: data only
#   potluck_player/defaults/branding.json   app_name, tagline, window_title_format   (keep "app_id" so saved settings survive)
# Regenerate everything that carries the name:
python tools/gen_desktop.py && python tools/gen_iss.py && python tools/gen_wxs.py
python tools/rebrand_skin.py skins/<Original>.dsf --name Violet --title "Potluck Player"      # optional personal copy of a third-party skin
# Code and packaging names (search and replace, then run the tests):
#   package dir potluck_player/ -> potluck_player/   pyproject.toml name/entry point/urls   flake.nix pname
#   packaging/nixpkgs/package.nix pname/attr   build scripts (BRAND via tools/brand.py)   .github/workflows   README/PRD/docs
grep -rIl "potluck_player" . --exclude-dir=.git --exclude-dir=.venv-build --exclude-dir=dist | sort
# Ask the maintainer to run this for you: it is a one-commit change plus a repository rename on GitHub.
```
