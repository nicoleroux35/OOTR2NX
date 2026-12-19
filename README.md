# OOTR2NX

**OOTR2NX** is a source fork of [Ounce2NX](https://github.com/arthur-moebios/Ounce2NX)
with a ready-to-use portable PC assistant for *Zelda: Ocarina of Time* (Switch 2,
update 131072) on a Switch 1, plus the latest performance/memory audit fixes.
It runs Switch 2 games natively on a Switch 1 from your own game dumps, and
each game gets its own installable NSP.

The game's code runs directly on the Switch 1. Ounce2NX fills in what the
Switch 1 is missing and converts the game's shaders for its GPU.

## Repository layout

| Path | Contents |
|---|---|
| `portable/` | Source of the **OOTR2NX** portable PC app (`o2n_auto.py`, launchers, docs). The binary payload and built outputs are not committed |
| `docs/` | Documentation index, architecture, profile and engine-switch references, audit report, testing, troubleshooting, glossary |
| `tests/` | Host unit tests (C/Python; optional simulator dependencies skip gracefully) |
| `src/`, `include/`, `app/`, `config/` | Ounce2NX-compatible runtime, settings app, desktop app, headers and build configuration |
| `tools/`, `scripts/` | Offline shader/NUP/RomFS/movie tools and build, pack, copy scripts |
| `games/oot-test/` | Zelda: Ocarina of Time profile, patches, shader settings and test history |
| `third_party/` | Vendored third-party sources and licences |

## OOTR2NX portable package

In the ready-to-use release, the portable bundle layout is:

- `OOTR2NX/` — the PC application and its `payload/` (bundled Python, tools,
  prebuilt runtime and embedded copy of this repository);
- `output/` — generated packs, NSP and `game.ini`;
- `README.txt`, `COMPLETE-GUIDE.md`, `COMPLETE-TUTORIAL.md` — user guides.

The portable application uses the embedded repository automatically; no
repository path has to be entered. Its source is in [`portable/`](portable/README.md),
with developer documentation in [`portable/DEVELOPER.md`](portable/DEVELOPER.md).

- Packaged runtime: build `7ba822e8023de567` (clean build, no warnings).
- Profile: `games/oot-test` EVT204 + audit fixes (`memory_game_budget_mib = 1792`,
  `gpu_map_quick = on`, `shader_prefetch_mib = 64`).
- Audit fixes: early 40 MiB mesh ring at first game queue creation with 250 ms
  retry backoff, prefetch oldest-entry eviction instead of skipping reads, and
  throttled GPU arena failure logging. Not console-tested yet; see
  [PROGRESS.md](games/oot-test/PROGRESS.md).

**Never share generated game data, keys or dumps.** The public repository
intentionally contains no game files, keys, NSPs, shader/movie packs, RomFS
images, local profile icons or local configuration. See
[CONTRIBUTING.md](CONTRIBUTING.md) and [SECURITY.md](SECURITY.md).

## Games (work in progress)

Each game has a profile in `games/`, with a page of its own:

| Game | Page | State |
|---|---|---|
| Pokopia | [games/pokopia](games/pokopia/README.md) | In progress |
| Mario Tennis Fever | [games/mariotennis](games/mariotennis/README.md) | In progress |
| Fast Fusion | [games/fast-fusion](games/fast-fusion/README.md) | In progress |
| Donkey Kong Bananza | [games/bananza](games/bananza/) | Experimental, needs overclocking |
| Zelda: Ocarina of Time | [games/oot-test](games/oot-test/README.md) | Experimental, in this fork: see below |

The desktop app shows experimental games. To hide them, set
**Settings** > **Experimental** to **Hidden**.

## Zelda: Ocarina of Time (this fork)

This fork works toward the Switch 2's Zelda: Ocarina of Time. Status on
2026-12-16 (EVT204):

- **Works:** the game boots, plays its movies, loads saves and plays. The
  menus and the 3D picture are right; `language = pt-BR` in its game.ini
  gives Brazilian Portuguese. Memory holds over long runs; since EVT199 the
  runtime leaves its own memory out of what the game is told (from
  WhiteCoreWebUI's fork), so no fixed trim is needed.
- **Speed:** too slow to enjoy in the heavier places. On battery (GPU at 614
  MHz) temples and the desert reach 20 to 60 fps, but Kakariko takes 60 ms
  or more a frame. The cost is spread over about a thousand draws a pass and
  the emulated mesh shaders, not the pixels: a smaller picture (EVT198) gave
  nothing. The vertex and pixel shaders with raw memory reads save 3.5 to 5
  ms a frame with the mesh shaders' quicker reads (EVT203: a fix pack from
  `tools/shaders/o2n_rawflat.py`), not enough to feel.
- **Cut for speed:** grass, plants and ivy, rain, the 1000x1000 shadow maps;
  fewer lights, fog cells and environment map faces. The trees' leaves are
  drawn. The settings app has Object detail and Foliage distance rows
  (EVT200, EVT201), and a Frame rate row (EVT204: adaptive 20/30/60). Keep
  detail at Lower, as Lowest loses water. Docked (GPU at 922 MHz), Hyrule
  Field and the market run at 15 to 29 fps.
- **The author's research ideas are done for now.** What is left untried is
  listed at the end of [PROGRESS.md](games/oot-test/PROGRESS.md#where-this-stands-12-16).
  Pull requests are welcome. What could go back upstream, split into small
  PRs: [docs/upstream-prs.md](docs/upstream-prs.md).

More about it:

- [The profile's page](games/oot-test/README.md): the state in detail, how it
  runs on a Switch 1, settings and setup
- [Test by test](games/oot-test/PROGRESS.md): the whole road so far, with
  console screenshots
- [Performance and memory audit 2026-12-19](docs/audit-2026-12-19.md): measured
  baseline, implemented fixes, pending console validation

## What you need

- A Switch 1 with Atmosphère, signature patches and an NSP installer
- Your own dump of the game: its `exefs` and `romfs` folders, or a `.nup`
  file
- Your console's keys (`prod.keys`)
- A PC with Linux, or Windows with WSL2
- A way to copy files to the SD card: an FTP app on the Switch, USB, or a
  card reader
- ffmpeg, if you want to re-encode a game's movies

## Getting started on Linux

1. Download `Ounce2NX-x86_64.AppImage` from
   [Releases](https://github.com/arthur-moebios/Ounce2NX/releases) and
   start it:

   ```bash
   chmod +x Ounce2NX-x86_64.AppImage
   ./Ounce2NX-x86_64.AppImage
   ```

2. In **Setup**, choose your keys file.
3. In **Console**, choose how to reach the SD card and test the connection.
4. In **Games**, open your game and follow its steps: choose the dump,
   build the title, build the shader pack and the movie pack, copy
   everything to the console.
5. On the Switch, install `/switch/ounce2nx/install/<Name>.nsp` with your
   NSP installer. Then start the game from the home screen.

You can change each game's settings in the **Ounce2NX** app in the homebrew
menu.

To copy the files yourself, see
[docs/usage.md](docs/usage.md#copying-by-hand).

## Windows (WSL2)

Run the AppImage in WSL2 with Ubuntu.

- The window needs the OpenGL drivers:
  `sudo apt install libgl1-mesa-dri`
- File dialogs need zenity: `sudo apt install zenity`. Without it, you type
  the path. A Windows path like `D:\switch\prod.keys` works too.
- Movie re-encoding needs ffmpeg: `sudo apt install ffmpeg`
- WSL2 gets half of your PC's memory. If a shader pack build runs out of
  memory, give WSL2 more in WSL Settings and restart it with
  `wsl --shutdown`.
- Keep your dump in the Linux file system, for example in your home folder.
  Reading from `/mnt/c` is slow.
- USB copying is tested on Linux, not in WSL2.

## Building from source

With devkitPro installed:

```bash
./scripts/bootstrap.sh
source scripts/env.sh
make shader-tools
make gui
```

Details in [docs/building.md](docs/building.md). The command line tools are
in [docs/usage.md](docs/usage.md).

## Documentation

Start with [docs/README.md](docs/README.md) for the full documentation index.

- [portable/README.md](portable/README.md): portable application user guide
- [portable/DEVELOPER.md](portable/DEVELOPER.md): portable application internals and pipeline
- [portable/README.txt](portable/README.txt), [portable/COMPLETE-GUIDE.md](portable/COMPLETE-GUIDE.md),
  [portable/COMPLETE-TUTORIAL.md](portable/COMPLETE-TUTORIAL.md): portable package guides
- [docs/architecture.md](docs/architecture.md): architecture, boot flow,
  memory/GPU/video systems, frame-ahead/sync-ahead, geometry fold, diagnostics
- [docs/usage.md](docs/usage.md): the command line tools
- [docs/building.md](docs/building.md): building from source
- [docs/profile.md](docs/profile.md): game profiles
- [docs/engine-switches.md](docs/engine-switches.md): GPU and memory
  switches for a profile
- [docs/romfs.md](docs/romfs.md): preparing a large game's RomFS
- [docs/testing.md](docs/testing.md): builds, tests, smoke checks, console validation
- [docs/audit-2026-12-19.md](docs/audit-2026-12-19.md): latest performance/memory audit
- [docs/troubleshooting.md](docs/troubleshooting.md): consolidated troubleshooting
- [docs/glossary.md](docs/glossary.md): terms and acronyms
- [docs/gui.md](docs/gui.md): the desktop app
- [docs/faq.md](docs/faq.md): questions and answers
- [docs/licences.md](docs/licences.md): third-party licences

Directory maps: [src/runtime](src/runtime/README.md),
[src/common](src/common/README.md), [src/game](src/game/README.md),
[src/settings](src/settings/README.md), [src/gui](src/gui/README.md),
[include/o2n](include/o2n/README.md), [tools](tools/README.md),
[scripts](scripts/README.md).

## Legal

Only use dumps of games you own, on a console you own.

Ounce2NX contains no game files, keys or Nintendo code. Your keys stay on
your PC and are only used to pack the title. What you build from your dump
(titles, shader packs, movie packs) contains game data, so don't share it.

Questions about getting games, keys or dumps will be closed.

Ounce2NX is not affiliated with Nintendo. Nintendo Switch is a trademark of
Nintendo. Game names belong to their owners.

## Credits

- [traumzip](https://github.com/traumzip): Ounce2NX itself, which this
  fork builds on; the Zelda port also takes the shader packs' unbuffered
  reads and the log's larger buffer from 0.1.4
  ([5afa1fe](https://github.com/traumzip/Ounce2NX/commit/5afa1fe)); since
  EVT180 main is built on 0.1.5, merged whole, and the Zelda profile uses its
  `gpu_skip` diagnostic, extended to mesh draws, to leave out the plants (EVT183)
- [P4rfa1t](https://github.com/P4rfa1t/Ounce2NX): the shader compiler's
  products by negative constants
  ([7749df3](https://github.com/P4rfa1t/Ounce2NX/commit/7749df3b493be0c4cd6a09cf1158491cd26d917b)),
  the exit of shaders that return early
  ([96ed2e9](https://github.com/P4rfa1t/Ounce2NX/commit/96ed2e95316f6f9708768348a3f32314737e07aa)),
  and the idea behind the quicker reads by GPU address in mesh shaders
  ([traumzip/Ounce2NX#60](https://github.com/traumzip/Ounce2NX/pull/60))
- [nmorgowicz](https://github.com/nmorgowicz/Ounce2NX): the same exit fix,
  in the form used here
  ([10db3ac](https://github.com/nmorgowicz/Ounce2NX/commit/10db3ac1bfeb4ff52b1fe8b0212e97b827ad6c77))
- [ad3333m](https://github.com/ad3333m/Ounce2NX): command memory that ends
  past its pool
  ([16b96f3](https://github.com/ad3333m/Ounce2NX/commit/16b96f3158c602ce0ab0befd54eb53b219cd1fc3))
- [WhiteCoreWebUI](https://github.com/WhiteCoreWebUI): Zelda tests on
  another Switch 1 and findings used here: the check of depth-only mesh
  shaders, the mesh shaders missing from the pack, packing at a higher
  priority when memory is short, and the textures left in the Switch 2's
  byte order when the game fills them without a flush (EVT178)
  ([issue #1](https://github.com/arthur-moebios/Ounce2NX/issues/1)); and
  memory brought in for a thread that faults inside a preemption-free
  section, outside the exception, packed memory moved to a file on the
  SD card, and the runtime's own memory left out of what the game is told
  (EVT199)
  ([2e96055](https://github.com/WhiteCoreWebUI/Ounce2NX/commit/2e96055))
- [robbcocco](https://github.com/robbcocco): the IPC buffers a request in
  flight keeps from memory passes
  ([49a13ff](https://github.com/robbcocco/Ounce2NX/commit/49a13ff26f120f213f4c6f9da4fd712e0ca11413))
- [devkitPro](https://devkitpro.org/), [libnx](https://github.com/switchbrew/libnx),
  deko3d and uam: toolchain, system library and graphics
- [nxnative](https://github.com/seedds/nxnative): the video decoder
  protocol, the Switch 2 shader decoder, the shader extractor's design and
  the CRA archive reader
- Ryujinx's shader library: shader translation
- [Atmosphère](https://github.com/Atmosphere-NX/Atmosphere): kernel
  reference
- [nx-hbloader](https://github.com/switchbrew/nx-hbloader): how game code is
  loaded
- [libvpx](https://chromium.googlesource.com/webm/libvpx): movie decoding
- [AMD FidelityFX Super Resolution 1](https://github.com/GPUOpen-Effects/FidelityFX-FSR):
  upscaling, and the edge direction and length formulas of Zelda's resize
  (EVT165)
- [Mesa](https://gitlab.freedesktop.org/mesa/mesa)'s NAK compiler,
  Ryujinx's decoder tables and yuzu's instruction list: the encoding of
  Maxwell's image atomics (EVT165)
- Timothy Lottes' FXAA 3.11: the anti-aliasing algorithm
- [borealis](https://github.com/xfangfang/borealis): the settings app and
  desktop app UI
- [hacBrewPack](https://github.com/gayhearts/hacBrewPack) and
  [Mbed TLS](https://github.com/Mbed-TLS/mbedtls): NSP packing
- [IBM Plex](https://github.com/IBM/plex), [stb](https://github.com/nothings/stb),
  [SDL2](https://libsdl.org),
  [python-build-standalone](https://github.com/astral-sh/python-build-standalone),
  the [AppImage runtime](https://github.com/AppImage/type2-runtime) and the
  .NET runtime

Licence texts: [docs/licences.md](docs/licences.md).

## License

MIT, see [LICENSE](LICENSE).
