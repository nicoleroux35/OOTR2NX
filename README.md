<div align="center">
  <img src="portable/assets/icon.jpg" alt="OOTR2NX icon" width="150">
  <h1>OOTR2NX</h1>
  <p><strong>Portable Ounce2NX fork for running <em>Zelda: Ocarina of Time</em> (Switch 2) on a Switch 1</strong></p>
  <p>
    <a href="https://github.com/nicoleroux35/OOTR2NX/releases">Releases</a> ·
    <a href="docs/README.md">Documentation</a> ·
    <a href="https://nicoleroux35.github.io/OOTR2NX/demo.html">▶ Watch demo</a> ·
    <a href="docs/audit-2026-12-19.md">Performance audit</a> ·
    <a href="https://github.com/arthur-moebios/Ounce2NX">Upstream Ounce2NX</a>
  </p>
</div>

## Overview

**OOTR2NX** is a source fork of [Ounce2NX](https://github.com/arthur-moebios/Ounce2NX)
focused on *Zelda: Ocarina of Time* (Switch 2, update `131072`) running natively on
Switch 1 from your own game dump. It combines the Ounce2NX runtime and tools with
a portable Windows/Linux assistant, a tuned Zelda profile, and performance/memory
audit fixes.

The game's code runs directly on the Switch 1. Ounce2NX fills in what the Switch 1
is missing and converts the game's shaders for its GPU. Each game gets its own
installable NSP, built locally from your own files.

## Software screenshot

![OOTR2NX portable application on Windows](docs/images/ootr2nx-gui.png)

*The OOTR2NX portable assistant (`portable/o2n_auto.py`) on Windows 11 after
**Check environment**. Example paths are shown.*

## Demo

▶ **[Watch the OOTR2NX demo video](https://nicoleroux35.github.io/OOTR2NX/demo.html)**
— embedded HTML5 player ([source](docs/demo.html))

Direct MP4: <https://files.catbox.moe/rjwkgf.mp4>

GitHub strips HTML5 `<video>` tags from Markdown, so the player is hosted on the
dedicated [demo page](https://nicoleroux35.github.io/OOTR2NX/demo.html) served
from `docs/` (source in [`docs/demo.html`](docs/demo.html)).

## Downloads

Ready-to-use portable bundles are attached to the [latest release](https://github.com/nicoleroux35/OOTR2NX/releases/latest):

| Platform | Asset | Size | Notes |
|---|---|---|---|
| Windows x64 | [`OOTR2NX-Portable-Windows-v1.0.0.zip`](https://github.com/nicoleroux35/OOTR2NX/releases/download/v1.0.0/OOTR2NX-Portable-Windows-v1.0.0.zip) | 208.6 MiB | Bundled Python, tools and runtime; extract and run `OOTR2NX\OOTR2NX.bat` |
| Linux x64 | [`OOTR2NX-Portable-Linux-v1.0.0.tar.gz`](https://github.com/nicoleroux35/OOTR2NX/releases/download/v1.0.0/OOTR2NX-Portable-Linux-v1.0.0.tar.gz) | 47.0 MiB | System Python 3, libzstd and Mesa EGL; extract and run `bash OOTR2NX/OOTR2NX.sh` |
| Checksums | [`SHA256SUMS.txt`](https://github.com/nicoleroux35/OOTR2NX/releases/download/v1.0.0/SHA256SUMS.txt) | 205 B | SHA-256 checksums of both archives |

Each archive embeds a clean copy of this repository and a `LICENSES/` folder with
third-party notices and source pointers. No game files, keys, dumps, NSPs, packs
or generated outputs are included.

## Highlights

- **Portable all-in-one assistant** (`portable/o2n_auto.py`): Windows and Linux
  GUI/CLI pipeline from a `.nup` dump to a ready SD card or Switch over FTP.
  The ready-to-use bundle includes bundled Python, prebuilt runtime, shader and
  RomFS tools, and the embedded repository — no repository path to enter.
- **Zelda: Ocarina of Time profile** (`games/oot-test`): EVT204 profile with
  patches, shader settings, adaptive frame rate, object/foliage detail controls
  and test history.
- **Performance and memory audit (2026-12-19)**: early 40 MiB mesh ring at first
  game queue creation, 250 ms retry backoff, oldest-entry prefetch eviction, and
  throttled GPU arena failure logging. Budget tuned to `memory_game_budget_mib = 1792`
  with `gpu_map_quick = on`. Console validation of the audit build is still pending;
  see the [audit report](docs/audit-2026-12-19.md).
- **Complete source tree**: runtime, desktop app, settings app, offline tools,
  tests, build scripts and English documentation.
- **No game data in the repository**: use your own dump and keys.

## Project status

Status on 2026-12-16 (EVT204) for the Zelda profile:

- **Works:** the game boots, plays its movies, loads saves and plays. The menus
  and the 3D picture are right; `language = pt-BR` in its `game.ini` gives
  Brazilian Portuguese. Memory holds over long runs; since EVT199 the runtime
  leaves its own memory out of what the game is told, so no fixed trim is needed.
- **Speed:** too slow to enjoy in the heavier places. On battery (GPU at 614 MHz)
  temples and the desert reach 20 to 60 fps, but Kakariko takes 60 ms or more a
  frame. The cost is spread over about a thousand draws a pass and the emulated
  mesh shaders, not the pixels. The vertex and pixel shaders with raw memory reads
  save 3.5 to 5 ms a frame with the mesh shaders' quicker reads (EVT203).
- **Cut for speed:** grass, plants and ivy, rain, the 1000x1000 shadow maps;
  fewer lights, fog cells and environment map faces. The settings app has Object
  detail, Foliage distance and Frame rate (adaptive 20/30/60) rows. Docked (GPU at
  922 MHz), Hyrule Field and the market run at 15 to 29 fps.
- **What is left:** listed at the end of
  [PROGRESS.md](games/oot-test/PROGRESS.md#where-this-stands-12-16). Upstreamable
  pieces are split into small PRs in [docs/upstream-prs.md](docs/upstream-prs.md).

## Repository layout

| Path | Contents |
|---|---|
| `portable/` | Source of the **OOTR2NX** portable PC app (`o2n_auto.py`, launchers, docs, app icon). The binary payload and built outputs are not committed |
| `docs/` | Documentation index, architecture, profile/engine references, audit report, testing, troubleshooting, glossary, demo player page, screenshots |
| `tests/` | Host unit tests (C/Python; optional simulator dependencies skip gracefully) |
| `src/`, `include/`, `app/`, `config/` | Ounce2NX-compatible runtime, settings app, desktop app, headers and build configuration |
| `tools/`, `scripts/` | Offline shader/NUP/RomFS/movie tools and build, pack, copy scripts |
| `games/oot-test/` | Zelda: Ocarina of Time profile, patches, shader settings and test history |
| `games/` | Other game profiles: Pokopia, Mario Tennis Fever, Fast Fusion, Donkey Kong Bananza |
| `third_party/` | Vendored third-party sources and licences |

## OOTR2NX portable package

In the assembled release bundle, the layout is:

- `OOTR2NX/` — the PC application and its `payload/` (bundled Python, tools,
  prebuilt runtime and an embedded copy of this repository);
- `output/` — generated packs, NSP and `game.ini`;
- `README.txt`, `COMPLETE-GUIDE.md`, `COMPLETE-TUTORIAL.md` — user guides.

The portable application automatically uses the embedded repository; no
repository path has to be entered. Its source lives in
[`portable/`](portable/README.md), with developer documentation in
[`portable/DEVELOPER.md`](portable/DEVELOPER.md).

- Packaged runtime: build `7ba822e8023de567` (clean build, no warnings).
- Profile: `games/oot-test` EVT204 + audit fixes (`memory_game_budget_mib = 1792`,
  `gpu_map_quick = on`, `shader_prefetch_mib = 64`).
- Audit fixes: not console-tested yet; see
  [docs/audit-2026-12-19.md](docs/audit-2026-12-19.md).

## Getting started

### With a ready-to-use portable bundle

1. On **Windows**, launch `OOTR2NX.bat`; on **Linux**, run `bash OOTR2NX.sh`
   inside the `OOTR2NX/` folder.
2. Choose your `.nup` file, `prod.keys`, output folder and extracted dump folder.
3. Choose the target: SD card (card reader), Switch over FTP, or USB/MTP on
   Linux. Enable clean/replace legacy files if upgrading from Ounce2NX.
4. Click **Run all** through the portable assistant (or **Check environment**
   first). The pipeline builds the title, shader pack, movie pack, prepared RomFS
   image and `game.ini`, then copies everything to the target.
5. On the Switch, install `/switch/ounce2nx/install/Zelda Ocarina of Time.nsp`
   with your NSP installer and start it from the HOME menu.

For details, see [portable/README.md](portable/README.md),
[portable/COMPLETE-GUIDE.md](portable/COMPLETE-GUIDE.md) and
[portable/COMPLETE-TUTORIAL.md](portable/COMPLETE-TUTORIAL.md).

### What you need

- A Switch 1 with Atmosphère, signature patches and an NSP installer
- Your own dump of the game: its `exefs` and `romfs` folders, or a `.nup` file
- Your console's keys (`prod.keys`)
- A PC with Linux or Windows (the portable bundle includes its own tools)
- A way to copy files to the SD card: FTP, USB, or a card reader
- `ffmpeg` if you want to re-encode a game's movies

### Command line

```bash
python o2n_auto.py --check-env
python o2n_auto.py --cli --nup "/path/game.nup" --keys "/path/prod.keys" --sd "D:\\" --clean
```

More commands and manual copy instructions: [docs/usage.md](docs/usage.md).

### Building from source

With devkitPro installed:

```bash
./scripts/bootstrap.sh
source scripts/env.sh
make shader-tools
make gui
```

Host tests (no Switch or game dump required; optional simulator dependencies skip):

```bash
python3 -I -m unittest discover -s tests -p "test_*.py" -v
```

Public-tree hygiene check (also installed as the pre-commit hook):

```bash
bash scripts/check-public-tree.sh
```

Build details: [docs/building.md](docs/building.md). Test coverage and console
validation checklist: [docs/testing.md](docs/testing.md).

## Documentation

Start with the [documentation index](docs/README.md).

- [portable/README.md](portable/README.md): portable application user guide
- [portable/DEVELOPER.md](portable/DEVELOPER.md): portable application internals and pipeline
- [portable/README.txt](portable/README.txt), [portable/COMPLETE-GUIDE.md](portable/COMPLETE-GUIDE.md),
  [portable/COMPLETE-TUTORIAL.md](portable/COMPLETE-TUTORIAL.md): portable package guides
- [docs/architecture.md](docs/architecture.md): architecture, boot flow,
  memory/GPU/video systems, frame-ahead/sync-ahead, geometry fold, diagnostics
- [docs/audit-2026-12-19.md](docs/audit-2026-12-19.md): performance/memory audit
- [docs/profile.md](docs/profile.md): game profiles
- [docs/engine-switches.md](docs/engine-switches.md): GPU and memory switches
- [docs/romfs.md](docs/romfs.md): preparing a large game's RomFS
- [docs/testing.md](docs/testing.md): build, host tests, smoke checks, console validation
- [docs/troubleshooting.md](docs/troubleshooting.md): consolidated troubleshooting
- [docs/glossary.md](docs/glossary.md): terms and acronyms
- [docs/gui.md](docs/gui.md): desktop app
- [docs/faq.md](docs/faq.md): questions and answers
- [docs/licences.md](docs/licences.md): third-party licences
- [games/oot-test/README.md](games/oot-test/README.md): Zelda profile in detail
- [games/oot-test/PROGRESS.md](games/oot-test/PROGRESS.md): test-by-test history

Directory maps: [src/runtime](src/runtime/README.md), [src/common](src/common/README.md),
[src/game](src/game/README.md), [src/settings](src/settings/README.md),
[src/gui](src/gui/README.md), [include/o2n](include/o2n/README.md),
[tools](tools/README.md), [scripts](scripts/README.md).

## Sources and credits

OOTR2NX builds on the work of many people and projects:

- **[Ounce2NX](https://github.com/arthur-moebios/Ounce2NX)**: the upstream project
  and runtime this fork is based on, including its documentation and tools.
- [traumzip](https://github.com/traumzip): Ounce2NX itself; the Zelda port takes
  the shader packs' unbuffered reads and the log's larger buffer from 0.1.4
  ([5afa1fe](https://github.com/traumzip/Ounce2NX/commit/5afa1fe)); main is built
  on 0.1.5 merged whole, and the profile uses its `gpu_skip` diagnostic extended
  to mesh draws (EVT183).
- [P4rfa1t](https://github.com/P4rfa1t/Ounce2NX): shader compiler products by
  negative constants
  ([7749df3](https://github.com/P4rfa1t/Ounce2NX/commit/7749df3b493be0c4cd6a09cf1158491cd26d917b)),
  early exit of shaders that return early
  ([96ed2e9](https://github.com/P4rfa1t/Ounce2NX/commit/96ed2e95316f6f9708768348a3f32314737e07aa)),
  and the idea behind quicker reads by GPU address in mesh shaders
  ([traumzip/Ounce2NX#60](https://github.com/traumzip/Ounce2NX/pull/60)).
- [nmorgowicz](https://github.com/nmorgowicz/Ounce2NX): the same early-exit fix
  in the form used here
  ([10db3ac](https://github.com/nmorgowicz/Ounce2NX/commit/10db3ac1bfeb4ff52b1fe8b0212e97b827ad6c77)).
- [ad3333m](https://github.com/ad3333m/Ounce2NX): command memory that ends past
  its pool
  ([16b96f3](https://github.com/ad3333m/Ounce2NX/commit/16b96f3158c602ce0ab0befd54eb53b219cd1fc3)).
- [WhiteCoreWebUI](https://github.com/WhiteCoreWebUI): Zelda tests on another
  Switch 1 and findings used here (depth-only mesh shaders, mesh shaders missing
  from the pack, packing at a higher priority when memory is short, textures left
  in the Switch 2 byte order when filled without a flush, EVT178)
  ([issue #1](https://github.com/arthur-moebios/Ounce2NX/issues/1)); memory for a
  thread faulting inside a preemption-free section, packed memory on file, and the
  runtime's own memory left out of what the game is told (EVT199)
  ([2e96055](https://github.com/WhiteCoreWebUI/Ounce2NX/commit/2e96055)).
- [robbcocco](https://github.com/robbcocco): IPC buffers a request in flight keeps
  from memory passes
  ([49a13ff](https://github.com/robbcocco/Ounce2NX/commit/49a13ff26f120f213f4c6f9da4fd712e0ca11413)).
- [devkitPro](https://devkitpro.org/), [libnx](https://github.com/switchbrew/libnx),
  deko3d and uam: toolchain, system library and graphics.
- [nxnative](https://github.com/seedds/nxnative): video decoder protocol, Switch 2
  shader decoder, shader extractor design and CRA archive reader.
- [Ryujinx](https://github.com/Ryujinx/Ryujinx): shader library and translation
  ([third_party/ryujinx-shader](third_party/ryujinx-shader)).
- [Atmosphère](https://github.com/Atmosphere-NX/Atmosphere): kernel reference.
- [nx-hbloader](https://github.com/switchbrew/nx-hbloader): how game code is loaded.
- [libvpx](https://chromium.googlesource.com/webm/libvpx): movie decoding.
- [AMD FidelityFX Super Resolution 1](https://github.com/GPUOpen-Effects/FidelityFX-FSR):
  upscaling and the edge direction/length formulas of Zelda's resize (EVT165).
- [Mesa](https://gitlab.freedesktop.org/mesa/mesa)'s NAK compiler, Ryujinx's
  decoder tables and yuzu's instruction list: encoding of Maxwell image atomics
  (EVT165).
- Timothy Lottes' FXAA 3.11: anti-aliasing algorithm.
- [borealis](https://github.com/xfangfang/borealis): settings app and desktop app UI.
- [hacBrewPack](https://github.com/gayhearts/hacBrewPack) and
  [Mbed TLS](https://github.com/Mbed-TLS/mbedtls): NSP packing.
- [IBM Plex](https://github.com/IBM/plex), [stb](https://github.com/nothings/stb),
  [SDL2](https://libsdl.org),
  [python-build-standalone](https://github.com/astral-sh/python-build-standalone),
  the [AppImage runtime](https://github.com/AppImage/type2-runtime) and the
  .NET runtime.

Vendored sources: `third_party/` · Licence texts:
[`docs/licences.md`](docs/licences.md) and
[`third_party/licenses/`](third_party/licenses/README.md).

## Legal

Only use dumps of games you own, on a console you own.

The Ounce2NX runtime and tools contain no game files, keys or Nintendo code. Your
keys stay on your PC and are only used to pack the title. Anything built from your
dump (titles, shader packs, movie packs, RomFS images) contains game data, so do
not share it. The bundled application icon is game artwork and remains the
property of its rights holder.

This project is not affiliated with Nintendo. Nintendo Switch is a trademark of
Nintendo. Game names and artwork belong to their respective owners.

## License

MIT — see [LICENSE](LICENSE). Third-party components remain under their own
licences; see [docs/licences.md](docs/licences.md).
