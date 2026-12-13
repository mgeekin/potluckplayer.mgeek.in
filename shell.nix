# Development shell.
#   nix-shell                                   # or:  nix develop
#   nix-shell --run 'python -m potluck_player movie.mkv'
#   nix-shell --run 'pytest tests/test_config.py tests/test_windows_registry.py'
# Provides Python with PySide6, python-mpv, pytest and Pillow, plus libmpv, mpv, yt-dlp and ffmpeg.
{ pkgs ? import <nixpkgs> { } }:
let
  py = pkgs.python3.withPackages (ps: [ ps.pyside6 ps.mpv ps.pillow ps.pytest ]);
  libmpv = pkgs.lib.getLib pkgs.mpv-unwrapped;
  qtPlugins = "${pkgs.qt6.qtbase}/${pkgs.qt6.qtbase.qtPluginPrefix}";
  # newer nixpkgs moved xorg.libX11 -> libx11 and xorg.libxcb -> libxcb (the old names print evaluation warnings)
  x11 = if pkgs ? libx11 then [ pkgs.libx11 pkgs.libxcb ] else [ pkgs.xorg.libX11 pkgs.xorg.libxcb ];
in
pkgs.mkShell {
  packages = [ py pkgs.mpv-unwrapped pkgs.yt-dlp pkgs.ffmpeg
    # `potluck` in the dev shell = the code in this folder (no build needed)
    (pkgs.writeShellScriptBin "potluck" ''exec ${py}/bin/python -m potluck_player "$@"'') ];
  QT_PLUGIN_PATH = "${qtPlugins}:${pkgs.qt6.qtwayland}/${pkgs.qt6.qtbase.qtPluginPrefix}";
  POTLUCK_PLAYER_LIBMPV = "${libmpv}/lib/libmpv.so";
  # /run/opengl-driver/lib holds the NixOS GPU drivers (fixes "Cannot load libcuda.so.1" and gives GPU decoding)
  LD_LIBRARY_PATH = "/run/opengl-driver/lib:" + pkgs.lib.makeLibraryPath ([
    libmpv pkgs.libGL pkgs.libxkbcommon pkgs.wayland pkgs.fontconfig pkgs.freetype pkgs.dbus
  ] ++ x11);
  # No shellHook that starts the app: `nix develop --command pytest ...` must stay non-interactive.
  shellHook = ''
    export PYTHONPATH="$PWD''${PYTHONPATH:+:$PYTHONPATH}"           # run from the repository root
    echo "Potluck Player dev shell. Run it from the source tree:  potluck FILE   (same as: python -m potluck_player FILE)"
    echo "Tests: pytest tests/test_config.py   |   installed copy: ./build-nixos.sh install"
    potluck
  '';
}
