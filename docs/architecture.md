# Architecture

This document describes how **Ounce2NX** and the **OOTR2NX** portable package
fit together. It is the entry point for developers; the per-directory READMEs
give the file-by-file detail.

In the source repository, the runtime/fork is the repository root, the
portable PC app source is in `portable/`, and host tests are in `tests/`. In
the assembled portable release, the app is `OOTR2NX/`, this repository is
embedded at `OOTR2NX/payload/OOTR2NX-main`, and generated output is in
`output/`.

## Layers

```text
OOTR2NX-Portable\
  README.txt, COMPLETE-GUIDE.md, COMPLETE-TUTORIAL.md   user documentation
  output\                                               generated packs, titles, game.ini
  OOTR2NX\                                              portable application
    OOTR2NX.bat / OOTR2NX.sh                            launchers
    o2n_auto.py                                         GUI + CLI pipeline
    o2n_auto_push.py                                    copy helper to SD/FTP/USB
    payload\
      python-win\                                       bundled Python 3.14 (Windows)
      bin\win\, bin\linux\                              NSP / RomFS tools, ffmpeg
      xlate-win\, xlate-linux\                          shader translator tools
      runtime\                                          prebuilt o2n-game.nso/.npdm
      OOTR2NX-main\                                     embedded source repository + build
  ...
```

The portable application is a PC-side orchestrator. It runs pack and build
tools from its embedded repository, copies files to the Switch SD card, and
does not run on the console. The console only sees the installed NSP and the
files under `/switch/ounce2nx/`.

## Source repository layout

| Directory | Role |
|---|---|
| `src/game/` | NSP entry point (`main.c`): finds the game folder from the program ID, loads `settings.ini`, calls `o2n_boot`. |
| `src/runtime/` | Everything from title start to game stop: boot, rewriting, gate, IPC, lazy memory, reclaim/packing, RomFS, NVN/deko3d graphics service, video decoding, crash/stall diagnostics. |
| `src/common/` | Portable C helpers shared by runtime, title and PC tools: config/INI, patches, NSO/NPDM parsing, RomFS helpers, slab allocator, logging, tests models. |
| `include/o2n/` | Public internal interfaces, constants, configuration schema and data types. |
| `src/settings/` | Switch homebrew settings app (`Ounce2NX.nro`, borealis C++17). |
| `src/gui/` | Linux/SDL2 desktop app (`make gui`) that drives `tools/engine/o2n_engine.py`. The portable OOTR2NX package uses `o2n_auto.py` instead. |
| `tools/` | Offline PC tools: shader extraction/translation/compilation, NUP/ZBIC/movie/RomFS helpers. |
| `scripts/` | Build/bootstrap, profile parsing, NSP packing, SD/FTP/USB transfer, log and pacing tools. |
| `app/` | devkitA64 Makefile for the runtime NSO (`build/o2n-game.nso`, `build/o2n-game.npdm`). |
| `config/` | Example settings, title NPDM template. |
| `games/` | Per-game profiles, patches, cave code and per-game README/PROGRESS pages. |
| `third_party/` | Vendored third-party sources with their licences. |
| `docs/` | This documentation set. |

## Boot and runtime flow

1. The installed title starts `src/game/main.c`.
2. It finds the matching folder under `sdmc:/switch/ounce2nx/games/`, reads
   `settings.ini`, and boots the game's own code through `o2n_boot`
   (`src/runtime/boot.c`).
3. The launcher sets up the lazy heap, applies the game's profile patches and
   installs the runtime hooks/gates. `src/runtime/layout.c` places modules in
   load order and reserves the patch/cave area.
4. The game code runs directly on the Switch 1 CPU; the runtime fills in
   missing Switch 2 behavior:
   - **SVC gate** (`gate.c`, `gate_asm.s`): traps SVCs, implements Switch 2
     services/quirks and forwards the rest.
   - **Instruction rewrite** (`rewrite.c`, `loader.c`): newer instructions are
     rewritten in place or redirected to per-site stubs.
   - **IPC/services** (`ipc.c`, `iface.c`, `s2only.c`, `ro.c`, `gfx.c`):
     Switch 2 service commands, local objects, applet/display hooks.
   - **Memory** (`commit_boot.c`, `commit_asm.s`, `reclaim.c`, `pack.c`,
     `packcard.c`, `zram.c`, `giveback.c`): lazy heap, reclaim, packing,
     card store, RAM compression and give-back.
   - **Graphics** (`nvn.c` on game threads, `nvn_dk.c` service thread,
     `nvn_vpool.c`, `nvn_upscale.c`): NVN entry points, deko3d backend,
     virtual pools, upscalers, presentation.
   - **RomFS and media** (`romfs_boot.c`, `romfs_io.c`, `movie.c`,
     `movie_vpx.c`, `vdec.c`, `vdec_vpx.c`): served image and video decoding.
5. Failed boot paths log the reason and show it only when the game cannot
   start (`boot.c`).

## Threading and constraints

- The game uses up to the 96 process threads allowed by the system. The
  runtime must not create extra unbounded threads; diagnostics run in the
  supervisor or existing workers (see `sup_census` in `boot.c`).
- Code that runs on game threads is listed in `GAME_THREAD_OBJS` in
  `app/Makefile`. It must avoid newlib/libnx thread state, blocking locks, and
  (where marked) FP/SIMD registers. `src/common/README.md` and
  `src/runtime/README.md` document these rules per file.
- The graphics service thread (`gfx_service.c`, `nvn_dk.c`) serializes GPU
  work and submits; game threads queue calls through the lock-free ring in
  `gfx.c`.
- The shader prefetch thread reads pack entries asynchronously ahead of the
  game's first use (`nvn_dk.c`, prefetch section).

## Memory model

- **Lazy heap** (`commit.c`, `commit_asm.s`): the game sees a large virtual
  heap (for example 9728 MiB for Zelda); chunks (default 64 KiB) are mapped on
  first fault.
- **Reclaim** (`reclaim.c`): when memory runs short, all-zero chunks are given
  back, with short thread pauses. `reclaim_urgent_below_mib` controls when a
  non-waiting pass runs in urgent form.
- **Packing** (`pack.c`, `packcard.c`, `o2n/packstore.h`): cold chunks are
  LZ4-compressed; `memory_pack_card` stores compressed chunks in
  `sdmc:/switch/ounce2nx/memory-pack.bin` so RAM can be returned and chunks
  can be read back later. Boot self-tests verify the exception paths.
- **RAM compression** (`zram.c`, `zheat.c`): optional alternative / complement
  for games that need it; mutually exclusive with the packer's full operation
  as documented in `docs/engine-switches.md`.
- **Give-back** (`giveback.c`): all-zero pages of GPU-only pools are returned
  to the system and re-zeroed on later GPU use.
- **Budgets and headroom** (`membudget.h`, `nvn_dk.c`): `memory_game_budget_mib`
  caps the free memory reported to the game; `gpu_map_headroom_mib` and
  `gpu_map_small_headroom_mib` reserve room for the game when GPU memory is
  mapped. `gpu_map_quick` maps small blocks immediately when they fit above
  the 4 MiB floor.
- **GPU arena**: `nvn_dk.c` allocates deko3d blocks from a slab-backed GPU
  arena grown with `svcSetHeapSize` in 8 MiB steps. The 40 MiB mesh draw ring
  is now allocated at creation of the first game queue when mesh switches are
  active; on failure it retries with a 250 ms backoff (`mesh_ring_made`).

## Graphics stack and mesh emulation

- `nvn.c` records the game's NVN calls from game threads into command records.
- `nvn_dk.c` replays them on the graphics service thread through deko3d:
  memory blocks, textures, sampler/pipeline state, shader loads, copies,
  barriers, submissions and presents. `nvn_priv.h` holds the shared host state.
- The Switch 1 has no mesh shader stage. A mesh shader is translated as a
  compute shader that writes vertices/indices into a per-queue **mesh ring**
  (40 MiB), followed by a barrier and ordinary indexed/direct draws with a
  pass-through vertex shader. Task shaders run as compute first; mesh draws can
  be batched (`gpu_mesh_batch`), checked for culling (`gpu_mesh_cull`), hidden
  vertex handling (`gpu_mesh_hidden`), etc. Details in `docs/engine-switches.md`
  and the `nvn_dk.c` section comments.
- Shaders are translated/compiled offline by `tools/shaders/o2n_shbuild.py`
  using uam and the xlate translator. `shaders.pack` holds modules keyed by
  game shader keys; `shaders.fix.pack` can override/extend it.
- `shaders.gsfold` lists geometry shaders folded into plain draws;
  `shaders.prekey` lets the runtime release shader code memory.

## Frame ahead

`gpu_frame_ahead = off | on | alternate` lets a game's wait for its frame
fence be answered once the graphics service thread has handed that frame's work
to the GPU and the GPU has passed the previous frame. The game can build its
next frame while the GPU draws the current one, never more than one frame
ahead. It is only safe for a game that keeps the data of two frames apart
(Zelda does not by default; Donkey Kong Bananza has its own profile notes).
When the fence is answered early, service calls that could take memory from
that work, change what it reads or read what it writes must wait for it first
(`frame_ahead_settle`, `frame_ahead_free` in `nvn_dk.c`).

## Sync waits answered ahead

`gpu_sync_ahead = off | on | alternate` answers a sync wait that a frame not
shown makes on a fence queued by a shown frame once the service thread has
run that fence, before the GPU has passed it. The game prepares the non-shown
frame while the GPU still draws the shown frame. This is only valid for games
whose non-shown frames write nothing the GPU still reads; unsafe or dependent
calls are settled through `sync_ahead_settle`/`sync_ahead_free` (`nvn_dk.c`).

## Geometry shader fold

`gpu_gs_fold = off | on | alternate` turns draws through a pass-through
geometry shader whose viewport mask/layer come only from uniform buffers into
separate draws for each destination viewport with no geometry stage. The
shader keys involved are listed in the pack's `shaders.gsfold`
(`tools/shaders/o2n_gsfold.py`). The runtime only folds when the boot bench
showed the layer register works (`o2n_nvn_bench_layer_register_ok`) and the
draw geometry is unchanged by the shader (`fold_why` in `nvn_dk.c`).

## Presentation, upscaling and timing

- `gfx.c` hooks display/VI operations; `gfx_service.c` is the graphics service
  thread; `nvn.c`/`nvn_dk.c` implement presents, swapchain images, sync and
  fences.
- `nvn_upscale.c` / `upscale.c` implement runtime present upscalers (bilinear
  + sharpening, FSR 1 stand-in) and the scene FXAA path; `include/o2n/upscale.h`
  holds the selection logic.
- `fpsblock.c`, `saltynx.c` update the NX-FPS block for overlay compatibility.
- Frame pacing and diagnostics use `o2n/queuetimes.h`, `o2n/passtime.h`,
  `o2n/gamelog.h`, `stall.c`, `src/common/cpuload.c` and the logging ring in
  `src/common/log.c`.

## RomFS, shader and movie packs

- `romfs_boot.c`/`romfs_io.c` serve the game's files from either the loose
  `romfs` folder or a prepared `romfs.o2n-image` (parts `0..N`) next to an
  empty `romfs` folder. `tools/romfs-prep/o2n_romfs_prep.py` builds the image
  (texture diet, model LODs, heap/RSTB lowering, image writer).
- `scripts/pack-game.py` builds `<Name>.nsp` with the runtime NSO, NPDM and
  NACP; `scripts/o2n_profile.py` parses profiles/patch lines.
- `tools/host/o2n_movies.py` builds `movies.pack`; `tools/shaders/` contains
  extraction, translation, mesh wrapping, fix-pack and prekey tools.

## Configuration and profiles

- Sources of settings, in increasing priority: compiled defaults
  (`include/o2n/config.h`), profile `games/<folder>/profile.ini` + `patches/*.ini`
  (+ `local.ini` paths), generated `game.ini` on the console, runtime settings.
  The settings app edits `games/<folder>/settings.ini` on the console.
- Each profile key is validated at boot; unknown or malformed values stop the
  boot with the line number. `docs/profile.md` covers profile structure and
  `docs/engine-switches.md` covers runtime/GPU/memory switches.
- `docs/engine-switches.md` is the main reference for all `game.ini` keys,
  including diagnostic switches.

## Portable automation

`OOTR2NX/o2n_auto.py` drives the PC-side flow from the embedded repository
`payload/OOTR2NX-main`:

1. check environment; 2. extract `.nup`; 3. verify dump; 4. write
`local.ini`/`.env` into the embedded repository; 5. build runtime/NSP;
6. extract shaders; 7. compile shader pack; 8. encode movies; 9. prepare
RomFS image; 10. generate `game.ini`; 11. prepare ZBIC `main`; 12. copy to
SD/FTP/USB with verification. Completed steps are skipped. See
`OOTR2NX/DEVELOPER.md` for the implementation map.

## Diagnostics

- `gpu_trails`, `gpu_queue_times`, `gpu_draw_timing`, `gpu_marks` add GPU
  timestamps; `gpu_black_watch` checks rendered frames; `gpu_readback`
  (diagnostic only) copies pixels back and can distort timing; `stall.c`
  dumps thread registers/call chains when the game stops presenting.
- Logs go to the SD card under `games/<folder>/logs/last.log` and
  `last-summary.txt`; `scripts/pacing.py` and `scripts/runlines.py` summarize
  pacing and memory/stall lines.
- `gpu_passthrough_test` runs hardware pass-through geometry tests at boot;
  `zalias_probe` tests code-memory aliases of lazy heap chunks.
- See `docs/audit-2026-12-19.md` and `docs/testing.md` for the latest audit
  evidence and validation protocol.

## Where to read next

- Directory details: `src/runtime/README.md`, `src/common/README.md`,
  `src/game/README.md`, `src/settings/README.md`, `src/gui/README.md`,
  `include/o2n/README.md`, `tools/README.md`, `scripts/README.md`.
- User and operator docs: `docs/README.md`.
- Portable app internals: `OOTR2NX/DEVELOPER.md`.
- Latest performance/memory audit: `docs/audit-2026-12-19.md`.
