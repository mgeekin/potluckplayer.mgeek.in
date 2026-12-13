# nix build                      -> ./result/bin/potluck
# nix run . -- a.mkv             -> run without installing
# nix run .#register-defaults    -> make it the default player for media files (per user)
# nix develop                    -> dev shell (same as `nix-shell`)
# NixOS:        imports = [ potluck.nixosModules.default ];
#               programs.potluck = { enable = true; defaultForMedia = true; };
# home-manager: imports = [ potluck.homeManagerModules.default ];  (same options)
#
# Written without a Nix machine at hand: attribute names were checked against nixpkgs-unstable, the syntax was parsed,
# but `nix build` has not been run. If it fails, send the error (see developer_tutorial.md, "Nix").
{
  description = "Potluck Player - a skinnable media player inspired by KMPlayer and Daum PotPlayer";
  inputs.nixpkgs.url = "github:NixOS/nixpkgs/nixos-unstable";

  outputs = { self, nixpkgs }:
    let
      systems = [ "x86_64-linux" "aarch64-linux" "x86_64-darwin" "aarch64-darwin" ];
      forAll = f: nixpkgs.lib.genAttrs systems (system: f nixpkgs.legacyPackages.${system});
      version = (builtins.fromTOML (builtins.readFile ./pyproject.toml)).project.version;   # single source of truth
      # same types as potluck_player/associations.py registers (the .desktop file in packaging/linux carries them too)
      mimeTypes = [
        "video/mp4" "video/x-matroska" "video/webm" "video/x-msvideo" "video/avi" "video/quicktime" "video/x-m4v"
        "video/mp2t" "video/mpeg" "video/x-ms-wmv" "video/x-flv"
        "audio/mpeg" "audio/mp3" "audio/flac" "audio/x-flac" "audio/ogg" "audio/opus" "audio/x-wav" "audio/wav"
        "audio/mp4" "audio/x-m4a" "audio/aac" "audio/x-aac" "audio/x-ms-wma" "audio/x-ape"
      ];
      mkPackage = pkgs:
        let
          inherit (pkgs) lib;
          py = pkgs.python3Packages;
          libmpv = lib.getLib pkgs.mpv-unwrapped;
          # keep build output, virtualenvs, the legacy prototype and third-party skin artwork out of the store
          src = lib.cleanSourceWith {
            src = ./.;
            filter = path: type:
              let b = baseNameOf path; in
              lib.cleanSourceFilter path type
              && !(builtins.elem b [ "dist" "build" ".venv" ".venv-build" ".working.basic.backup" "result" ".github" ])
              && !(lib.hasSuffix ".dsf" b);
          };
        in
        py.buildPythonApplication {
          pname = "potluck-player";
          inherit version src;
          pyproject = true;
          build-system = [ py.setuptools ];
          dependencies = [ py.pyside6 py.mpv py.olefile ];
          nativeBuildInputs = [ pkgs.qt6.wrapQtAppsHook ];
          buildInputs = [ pkgs.qt6.qtbase ] ++ lib.optional pkgs.stdenv.hostPlatform.isLinux pkgs.qt6.qtwayland;
          dontWrapQtApps = true;                    # wrapped below together with the python wrapper
          # pyproject.toml lists the pip names (PySide6-Essentials, python-mpv); nixpkgs ships them as pyside6 / mpv,
          # so nixpkgs' pythonRuntimeDepsCheck would fail with "... not installed". The deps are provided above.
          dontCheckRuntimeDeps = true;
          preFixup = ''
            makeWrapperArgs+=("''${qtWrapperArgs[@]}"
              --set POTLUCK_PLAYER_LIBMPV ${libmpv}/lib/libmpv${pkgs.stdenv.hostPlatform.extensions.sharedLibrary}
              --prefix PATH : ${lib.makeBinPath [ pkgs.yt-dlp ]}
              --prefix LD_LIBRARY_PATH : ${lib.makeLibraryPath [ libmpv pkgs.libGL ]}
              --prefix LD_LIBRARY_PATH : /run/opengl-driver/lib)   # NixOS GPU drivers (libcuda, VA-API, Vulkan)
          '';
          # launcher + icons: this is what makes it show up in menus and "Open with" (and lets the default-app
          # settings below refer to potluck_player.desktop)
          postInstall = ''
            install -Dm644 packaging/linux/potluck_player.desktop $out/share/applications/potluck_player.desktop
            substituteInPlace $out/share/applications/potluck_player.desktop \
              --replace-fail "Exec=potluck_player" "Exec=$out/bin/potluck"
            install -Dm644 potluck_player/assets/icon.svg $out/share/icons/hicolor/scalable/apps/potluck_player.svg
            install -Dm644 potluck_player/assets/icon-48.png  $out/share/icons/hicolor/48x48/apps/potluck_player.png
            install -Dm644 potluck_player/assets/icon-256.png $out/share/icons/hicolor/256x256/apps/potluck_player.png
          '';
          doCheck = false;                          # the GUI smoke tests need a display; run ./build-nixos.sh check
          meta = {
            description = "Skinnable media player inspired by KMPlayer and Daum PotPlayer (PySide6 + libmpv)";
            homepage = "https://github.com/prateekrajgautam/potluck-player";
            license = lib.licenses.gpl3Plus;
            mainProgram = "potluck";
            platforms = lib.platforms.unix;
          };
        };

      # options shared by the NixOS and home-manager modules
      moduleOptions = lib: pkgs: {
        enable = lib.mkEnableOption "Potluck Player";
        package = lib.mkOption {
          type = lib.types.package;
          default = mkPackage pkgs;
          defaultText = lib.literalMD "the potluck package of this flake";
          description = "Package to install.";
        };
        defaultForMedia = lib.mkEnableOption "Potluck Player as the default player for common video and audio types";
      };
    in
    {
      packages = forAll (pkgs: { default = mkPackage pkgs; potluck = mkPackage pkgs; });
      apps = forAll (pkgs:
        let p = mkPackage pkgs; in {
          default = { type = "app"; program = "${p}/bin/potluck"; };
          # nix run .#register-defaults  -> per-user default player (writes ~/.config/mimeapps.list)
          register-defaults = { type = "app"; program = "${pkgs.writeShellScript "register-defaults" ''
            exec ${p}/bin/potluck --register-defaults
          ''}"; };
        });
      checks = forAll (pkgs: { build = mkPackage pkgs; });
      devShells = forAll (pkgs: { default = import ./shell.nix { inherit pkgs; }; });
      overlays.default = final: _prev: { potluck = mkPackage final; };

      nixosModules.default = { config, lib, pkgs, ... }:
        let cfg = config.programs.potluck; in {
          options.programs.potluck = moduleOptions lib pkgs;
          config = lib.mkIf cfg.enable {
            environment.systemPackages = [ cfg.package ];
            # system-wide default applications (/etc/xdg/mimeapps.list); users can still override per user
            xdg.mime.defaultApplications = lib.mkIf cfg.defaultForMedia
              (lib.genAttrs mimeTypes (_: "potluck_player.desktop"));
          };
        };

      homeManagerModules.default = { config, lib, pkgs, ... }:
        let cfg = config.programs.potluck; in {
          options.programs.potluck = moduleOptions lib pkgs;
          config = lib.mkIf cfg.enable {
            home.packages = [ cfg.package ];
            xdg.mimeApps = lib.mkIf cfg.defaultForMedia {
              enable = true;
              defaultApplications = lib.genAttrs mimeTypes (_: [ "potluck_player.desktop" ]);
            };
          };
        };
    };
}
