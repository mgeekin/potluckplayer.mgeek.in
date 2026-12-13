# DRAFT for nixpkgs: copy to  pkgs/by-name/po/potluck-player/package.nix  in a nixpkgs checkout.
# Steps and checklist: developer_tutorial.md, section 11 "Publish in nixpkgs".
# Written from the flake that is built and tested on NixOS (flake.nix); this file itself has not been built inside a nixpkgs tree.
# Before opening the PR: set the source hash (let Nix tell you) and add the maintainer entry (maintainers-entry.nix).
{
  lib,
  stdenv,
  python3Packages,
  fetchFromGitHub,
  qt6,
  mpv-unwrapped,
  yt-dlp,
  libGL,
  nix-update-script,
}:

python3Packages.buildPythonApplication (finalAttrs: {
  pname = "potluck-player";
  version = "0.4.0";
  pyproject = true;

  src = fetchFromGitHub {
    owner = "prateekrajgautam"; # TODO: confirm the GitHub account/repo name
    repo = "potluck-player";
    tag = "v${finalAttrs.version}";
    hash = lib.fakeHash; # TODO: build once, copy the "got:" hash
  };

  build-system = [ python3Packages.setuptools ];

  dependencies = [
    python3Packages.pyside6
    python3Packages.mpv
    python3Packages.olefile
  ];

  nativeBuildInputs = [ qt6.wrapQtAppsHook ];

  buildInputs = [ qt6.qtbase ] ++ lib.optional stdenv.hostPlatform.isLinux qt6.qtwayland;

  dontWrapQtApps = true; # wrapped together with the python wrapper in preFixup

  # pyproject.toml names the pip distributions (PySide6-Essentials, python-mpv); nixpkgs ships them as pyside6 / mpv
  dontCheckRuntimeDeps = true;

  preFixup = ''
    makeWrapperArgs+=(
      "''${qtWrapperArgs[@]}"
      --set POTLUCK_PLAYER_LIBMPV ${lib.getLib mpv-unwrapped}/lib/libmpv${stdenv.hostPlatform.extensions.sharedLibrary}
      --prefix PATH : ${lib.makeBinPath [ yt-dlp ]}
      --prefix LD_LIBRARY_PATH : ${lib.makeLibraryPath [ (lib.getLib mpv-unwrapped) libGL ]}
      --prefix LD_LIBRARY_PATH : /run/opengl-driver/lib
    )
  '';

  postInstall = ''
    install -Dm644 packaging/linux/potluck_player.desktop $out/share/applications/potluck_player.desktop
    substituteInPlace $out/share/applications/potluck_player.desktop \
      --replace-fail "Exec=potluck_player" "Exec=$out/bin/potluck"
    install -Dm644 potluck_player/assets/icon.svg $out/share/icons/hicolor/scalable/apps/potluck_player.svg
    install -Dm644 potluck_player/assets/icon-48.png $out/share/icons/hicolor/48x48/apps/potluck_player.png
    install -Dm644 potluck_player/assets/icon-256.png $out/share/icons/hicolor/256x256/apps/potluck_player.png
  '';

  nativeCheckInputs = [ python3Packages.pytestCheckHook ];
  env.QT_QPA_PLATFORM = "offscreen";
  # imports the whole GUI module, which needs a GL stack inside the build sandbox
  disabledTests = [ "test_every_default_action_has_an_implementation" ];

  passthru.updateScript = nix-update-script { };

  meta = {
    description = "Skinnable media player inspired by KMPlayer and Daum PotPlayer, loads .dsf skins (PySide6 + libmpv)";
    homepage = "https://github.com/prateekrajgautam/potluck-player";
    changelog = "https://github.com/prateekrajgautam/potluck-player/releases/tag/v${finalAttrs.version}";
    license = lib.licenses.gpl3Plus; # matches LICENSE and pyproject.toml (libmpv builds are GPL)
    mainProgram = "potluck";
    platforms = lib.platforms.linux;
    maintainers = with lib.maintainers; [ prateekrajgautam ]; # needs the entry from maintainers-entry.nix in the same PR
  };
})
