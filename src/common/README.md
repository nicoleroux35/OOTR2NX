# Common

Portable code shared by the game title, the settings app, and the runtime.
Everything here builds on the PC too.

| File | Responsibility |
|---|---|
| `config.c` | INI load/save of `settings.ini` and `game.ini` (`include/o2n/config.h`) |
| `patch.c` | Profile word patches: parse, check against the code, apply |
| `peek.c` | `stall_dump` and probe expressions: parse and evaluate |
| `dump.c` | Find the ExeFS/RomFS of a dump under `sdmc:/switch/ounce2nx/games` |
| `remove.c` | What Remove deletes of a game on the SD card, the guard, the delete walk (settings app) |
| `nso.c` | NSO0 header validation, segment decompression and hash checks |
| `npdm.c` | META/ACI0/ACID parsing: thread info, permitted SVCs, Switch 1/2 layout |
| `codec.c` | LZ4 block decoder; SHA-256 (hardware on the console) |
| `romfs.c` | RomFS image metadata over the dump's `romfs` folder |
| `commit.c` | Lazy memory bookkeeping: mapped chunks, holes, zero scans |
| `slab.c` | Small allocator over one fixed arena (deko3d's allocations) |
| `nvn_cmd.c` | NVN command buffer records: write on game threads, walk at submit |
| `nvn_fmt.c` | NVN formats as deko3d image and vertex formats |
| `nvn_vmap.c` | NVN virtual pool rules: request checks, mapped runs, storage classes |
| `fpsblock.c` | The NX-FPS block for frame rate overlays: find it, update it per present |
| `textdraw.c` | Text on a pixel buffer, for the status strip |
| `log.c` | Lock-free log ring: any thread writes, one thread drains |
| `util.c` | Freestanding string/format helpers and the spinlock yield |
| `movie_core.c` | The movie decoder's queues, slots and deferred events (no locks, no clock) |
| `yuv.c` | VP8 / VP9 key frame size, I420 to NV12, NV12 to RGBA (NEON on the console) |

Additional common modules:

| File | Responsibility |
|---|---|
| `bisect.c` | Shader bisect phase math (`gpu_bisect`). |
| `clearskip.c` | Detect repeated identical clears (`gpu_clear_skip`). |
| `cpuload.c` | CPU time accounting for frame pacing (`o2n/cpuload.h`). |
| `dither.c` | Detect/flatten ordered-dither constant tables (`gpu_ordered_dither`). |
| `dksh_edit.c` | DKSH shader module edits at load time (`shader_depth_off` and helpers). |
| `giveback.c` | Give back zero pages of GPU-only pools; re-zero on use (`o2n/giveback.h`). |
| `gmem.c`, `gmem_cache.c` | Global-memory map/snapshot tables and cache. |
| `gsfold.c` | Geometry-shader folding rules and register/layer checks (`o2n/gsfold.h`). |
| `livesize.c` | Live scene size bookkeeping. |
| `nro.c` | Runtime-loaded NRO module metadata (`nn::ro`). |
| `nvn_state.c` | NVN state object storage and getters over deko3d state words. |
| `passtime.c` | GPU time-by-pass table helpers. |
| `pgate.c` | Present-gate/frame-skip model helpers (`o2n/pgate.h`). |
| `settings_model.c` | Settings-app row/choice model and option effect resolution. |
| `spanset.c` | Single-writer atomic address span set. |
| `texkeep.c` | Keeps finalized textures alive for already-recorded commands. |
| `upscale.c` | Upscaler selection and labels (sharpening, FSR 1, FXAA helper). |
| `vdec_core.c` | Protocol core for the `nn::codec` video decoder (portable, lock-free). |

`log.c`, `util.c`, `romfs.c`, `commit.c` and `nvn_cmd.c` also run on game
threads. They must stay free of newlib calls and floating point (see
`GAME_THREAD_OBJS` in `app/Makefile`).
