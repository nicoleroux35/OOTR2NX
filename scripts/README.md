# Scripts (`scripts`)

Host-side entry points for building, packing, copying and diagnosing. They run
on PC (Linux, WSL, or MSYS2 on Windows) and are called by `Makefile`, the
OOTR2NX portable app, or manually as documented in `docs/usage.md`,
`docs/building.md` and `docs/profile.md`.

## Build and bootstrap

| Script | Purpose |
|---|---|
| `bootstrap.sh` | Check toolchain/devkitPro, create `.env`, build hacBrewPack, fetch borealis, build runtime/settings. |
| `env.sh` | Export `O2N_ROOT`, `DEVKITPRO`, `DEVKITARM`, `DEVKITA64` and PATH for shell sessions. |
| `build.sh` | Wrapper around `make` with MSYS path handling. |
| `build-settings.sh` | CMake/Ninja build of the settings app (`switch` NRO or `desktop`). |
| `build-gui.sh` | Build the upstream desktop app (`src/gui`) with CMake/Ninja/SDL2; `ASAN=1` for sanitizers. |
| `build-shader-tools.sh` | Build patched uam, shader translator and extractor venv under `external/`. |
| `build-hacbrewpack.sh` | Build GPL-2.0 hacBrewPack with Mbed TLS 2.16.12 under `external/`. |
| `fetch-borealis.sh`, `fetch-fonts.sh`, `fetch-pfd.sh` | Fetch pinned UI/font/dialog dependencies under `external/`. |
| `build-appimage.sh`, `test-appimage.sh` | Create/test the Linux AppImage release artifact. |
| `build-toolkit.py` | Pack prebuilt tools for a release toolkit archive. |
| `check-build-id.py`, `runtime-build-id.sh` | Check/match runtime build ID in NSO and record it in `private/runtime-builds.txt`. |
| `release-notes.sh` | Print a version's release notes from `CHANGELOG.md`. |
| `collect-licenses.py` | Collect third-party licence texts for a build output folder. |

## Profiles, titles and packing

| Script | Purpose |
|---|---|
| `o2n_profile.py` | Profile INI parser/validator, local paths, title metadata and NSP path helpers. |
| `pack-game.py` | Build installable NSP `<Name>.nsp` from runtime NSO + profile + icon + keys; also `new` creates a profile. |
| `o2n_cave.py` | Assemble `asm/*.s` cave sources into `patches/*.ini`; `--check` validates. |
| `o2n_nso.py` | Read runtime NSO metadata and detect stock-uam builds. |
| `o2n_card.py` | SD card abstraction used by `sdftp.py` and `o2n_auto_push.py` (FTP, USB/MTP, filesystem card folder). |
| `sdftp.py` | Copy/pack helper: `write-ini`, `push-game`, `push-nsp`, `push-ini`, `push-pack`, `push-movies`, `push-romfs`, `push-settings`, `pull-logs`, `pull-modules`, `ls`/`rm`; also `stage-romfs`. |

## Diagnostics and checks

| Script | Purpose |
|---|---|
| `pacing.py` | Summarize frame pacing windows (`frame pacing:` lines) from a runtime log. |
| `runlines.py` | Compact report of memory stall, CPU and probe lines from a runtime log. |
| `check-public-tree.sh` | Reject keys, game data, private paths and oversized files from the public tree. |

## Conventions

- Scripts used by `pack-game.py`/`sdftp.py` accept `O2N_KEYS`, `O2N_OUTPUT`,
  `O2N_HACBREWPACK` and FTP variables from `.env` (see `docs/building.md`).
- `O2N_ROOT` points at the repository root; the portable bundle embeds it at
  `OOTR2NX/payload/OOTR2NX-main`.
- Do not commit `.env`, `local.ini`, `copied.json`, keys, dumps, generated NSPs
  or packs.
- Long-running tools should support resume and report actionable error messages
  with the failing command.
