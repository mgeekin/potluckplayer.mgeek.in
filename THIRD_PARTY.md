# Third-party components

This project is licensed under GPL-3.0-or-later (see `LICENSE`). It uses and, in binary releases, bundles the components below. Licenses are given from each project's own documentation: **verify them against the exact versions you ship** (`pip-licenses`, the libmpv build notes, the distro package).

| Component | Role | License | Bundled in releases? |
|---|---|---|---|
| mpv / libmpv | playback engine | GPL-2.0-or-later (default builds) or LGPL-2.1-or-later (when built without GPL parts) | yes (AppImage, .deb, Windows zip/installer, dmg); from nixpkgs on Nix |
| FFmpeg libraries (inside libmpv) | decoding | LGPL-2.1-or-later or GPL-2.0-or-later, depending on the build | yes, inside libmpv |
| Qt 6 and PySide6 | GUI toolkit and Python bindings | LGPL-3.0 (or GPL, or commercial) | yes (PyInstaller bundle); from nixpkgs on Nix |
| olefile | reads JetAudio `.jsk` skins (OLE2 containers) | BSD-2-Clause | yes |
| python-mpv | Python binding for libmpv | GPL-2.0-or-later or LGPL-2.1-or-later | yes |
| Python | runtime | PSF License | yes (PyInstaller bundle) |
| PyInstaller | freezes the app | GPL-2.0-or-later with the bootloader exception | build tool; its bootloader is embedded in the output |
| Pillow | icon generation | MIT-CMU (HPND) | build tool only |
| appimagetool | builds the AppImage | MIT | build tool only |
| Inno Setup, WiX Toolset | Windows installers | Inno Setup license; MS-RL (WiX 3) / MS-RL or OSMF terms (WiX 4+): check the version you use | build tools only |
| shinchiro/mpv-winbuild-cmake | source of `libmpv-2.dll` for Windows | GPL (the build bundles GPL parts) | the DLL, yes |
| yt-dlp | web URLs (optional) | Unlicense | no; found on `PATH` (the Nix package puts nixpkgs' yt-dlp on `PATH`) |

## What is deliberately not in this repository

- **Third-party skin artwork** (`*.dsf`) belongs to its authors and is never committed or bundled (`skins/*.dsf` is git-ignored). `tools/rebrand_skin.py` makes a re-coloured copy **for your own use**; redistributing it needs the skin author's permission.
- **Logos and trademarks** of others: "PotPlayer", "Daum" and "Kakao" are trademarks of their owners, "KMPlayer" of its owner. They are used only to describe what inspired this project. No affiliation.

## Original artwork in this repository

`potluck_player/assets/icon.svg` and the PNG/ICO/ICNS files generated from it, the vector icons in `potluck_player/icons.py` and the built-in skin **Potluck VFD** (`potluck_player/defaultskin.py`, every sprite drawn in code) were created for this project and are covered by the project license. Potluck VFD is *inspired by* the look of the BlackBoxVFD skins for Daum PotPlayer; none of their artwork, files or layout data is used.
