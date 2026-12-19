# Public internal headers (`include/o2n`)

Headers here are the contracts shared between the runtime, settings app, PC
tools and tests. Most implementation-internal state stays private
(`src/runtime/nvn_priv.h`, `movie_priv.h`, `vdec_priv.h`). Comments in each
header define invariants and accepted values; `docs/architecture.md` explains
how the subsystems interact.

## Configuration, profiles and patches

| Header(s) | Role |
|---|---|
| `config.h` | Complete `game.ini`/`settings.ini` schema (`O2nConfig`, `O2nGameInfo`), key defaults, validation line fields. |
| `patch.h`, `settings_model.h` | Profile word patches, options, settings-app row model. |
| `remove.h` | What the settings app may delete for a game. |
| `pgate.h`, `cubefaces.h`, `levelshift.h`, `flowhalf.h`, `foggrid.h` | Present-gate/frame-skip helpers and game-specific scene hooks. |
| `peek.h`, `gamelog.h` | Probe expressions, game debug-log capture and probe values. |

## Boot, CPU compatibility, IPC and logging

| Header(s) | Role |
|---|---|
| `boot.h`, `layout.h`, `loader.h`, `rewrite.h`, `version.h` | Boot orchestration, module layout, loader/heap setup, Cortex-A57 code rewriting. |
| `gate.h`, `hook.h`, `ipc.h`, `iface.h`, `s2only.h` | SVC gate, function hooks, Switch 2 IPC/service handling, Switch 2-only SDK hooks. |
| `log.h`, `util.h`, `spin.h`, `diagfile.h`, `stall.h` | Lock-free logging ring, freestanding utilities, spinlocks, diagnostic file writer and stall report. |

## Memory, reclaim and compression

| Header(s) | Role |
|---|---|
| `commit.h`, `commit_boot.h` | Lazy heap chunks, mapped/hole state, OOM wait/wake. |
| `reclaim.h`, `rpace.h`, `cardwhen.h` | Reclaim passes, urgent-pass policy, card write timing rules. |
| `pack.h`, `packcard.h`, `packstore.h` | LZ4-packed chunks, card store file and page store model. |
| `giveback.h`, `heapalias.h`, `zalias_probe.h`, `pinfault.h` | GPU-only zero-page give-back, lazy heap code aliases, alias probe, pinned faults. |
| `misalign.h`, `zram.h`, `zheat.h`, `zlap.h`, `zerofill.h` | Misaligned atomics, RAM compression and hot-chunk policy, zero-fill helpers. |
| `membudget.h`, `gpumap.h`, `held.h`, `slab.h`, `arena.h`, `slotmap.h`, `spanset.h` | Game memory budget, quick GPU map rule, held-memory accounting, allocators and span tables. |

## Graphics, NVN, deko3d and presentation

| Header(s) | Role |
|---|---|
| `gfx.h` | Graphics service thread RPC and runtime graphics hooks. |
| `nvn_abi.h`, `nvn_cmd.h`, `nvn_fmt.h`, `nvn_pack.h`, `nvn_state.h`, `nvn_vmap.h` | NVN ABI/constants, command records, format tables, shader pack format, state objects, virtual pool rules. |
| `gmem.h`, `gmem_cache.h`, `blocklinear.h`, `rawgob.h` | Global-memory maps/table cache, block-linear layouts, raw GOB helpers. |
| `passtime.h`, `queuetimes.h`, `cpuload.h`, `bisect.h` | GPU pass timing, queue turnaround accounting, CPU load, shader bisect diagnostics. |
| `upscale.h`, `clearskip.h`, `dither.h`, `dksh_edit.h`, `gsfold.h`, `texkeep.h`, `staledesc.h` | Present upscalers/FXAA, repeated-clear skip, ordered dither, DKSH edits, geometry-shader folding, texture keeping, stale descriptor tracking. |
| `fpsblock.h`, `saltynx.h` (runtime internal) | Frame-rate overlay block compatibility. |

## Media, RomFS and images

| Header(s) | Role |
|---|---|
| `romfs.h`, `romfs_io.h` | RomFS dump/image metadata and file I/O. |
| `movie.h`, `movie_core.h`, `vdec.h`, `vdec_core.h`, `yuv.h`, `codec.h` | SDK movie/decoder protocol, VP8/VP9 helpers, color conversion, codecs. |
| `nso.h`, `npdm.h`, `nro.h`, `dump.h`, `livesize.h`, `textdraw.h` | NSO/NPDM/NRO parsing, dump discovery, live scene size, text drawing. |

Note: configuration defaults and enum values should be changed in
`include/o2n/config.h` together with `src/common/settings_model.c`,
`src/settings/game_tab.cpp`, `config/settings.ini.example` and any docs under
`docs/`.
