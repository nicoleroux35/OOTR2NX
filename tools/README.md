# PC tools (`tools`)

Offline tools run on the PC to turn dumps, profiles and shader packs into data
the Switch 1 runtime can load. They are invoked by the OOTR2NX app, `make`
targets and the commands in `docs/usage.md`; `docs/romfs.md` details the RomFS
pipeline. Everything here runs on the host (Linux, WSL, or Windows via the
bundled Python/tools), not on the console.

## `tools/shaders/`

| Tool | Role |
|---|---|
| `o2n_shextract.py` | Extract Switch 2 shader records from ExeFS/RomFS (or modules) into a work folder. |
| `o2n_shbuild.py` | Translate via xlate, compile with uam, wrap mesh shaders, pack `shaders.pack`; supports resume, `--fix-pack`, profile `shaders.ini`. |
| `o2n_mesh.py`, `o2n_meshbuild.py` | Translate mesh/task shaders to compute + pass-through draw form (`--indexed-vs`, `--direct-out`, `--skip-hidden`, `--light-step`). |
| `o2n_hidden.py` | Hidden-vertex skipping pass for mesh shaders. |
| `o2n_probe.py` | Shader probe/instrumentation helpers. |
| `o2n_rawflat.py` | Rebuild shaders with raw memory helpers into a fix pack. |
| `o2n_gsfold.py` | Generate `shaders.gsfold` metadata for geometry-shader folding. |
| `o2n_shprekey.py` | Build optional `shaders.prekey` table. |
| `o2n_uamcheck.py` | Check patched uam binary/version support. |
| `o2n_cra.py` | Read CRA archive tables from game modules/RomFS. |

Large generated shader assets/licences are in subdirectories (`uam`, etc.)
and `third_party/`.

## `tools/host/`

| Tool | Role |
|---|---|
| `o2n_nup.py` | Inspect/extract `NUP` containers (updates/dumps) with zstd. |
| `o2n_zbic.py` | Decode ZBIC NSO and prepare the Switch 1-readable `main` (host-only; uses `zbic`/`libzstd`). |
| `o2n_romfs_image.c` | Small C writer that assembles RomFS image parts (`build/host/o2n_romfs_image`). |
| `o2n_romfs_pack.py` | Auxiliary RomFS packing helper. |
| `o2n_shpack.py` | Low-level shader pack writer/merger (main/fix packs). |
| `o2n_movies.py` | List/check/encode movies into `movies.pack` (needs ffmpeg with libvpx). |

## `tools/romfs-prep/`

| Tool | Role |
|---|---|
| `o2n_romfs_prep.py` | Orchestrates RomFS diet steps (`all` or individual stages); reads `games/<folder>/romfs.ini`. |
| `diet_build.py`, `diet_codec.py`, `diet_lib.py` | Texture diet (mip cutting/resampling) and codecs. |
| `bntx_list.py` | List BNTX texture metadata. |
| `fres_droplod.py` | Drop finest model LOD levels while preserving runtime objects. |
| `gldec.py` | BC6H/BC7 GPU/CPU decode via texconv/EGL. |
| `zsread.py` | Zstd-compressed game file reader with pack dictionary support. |

## `tools/engine/`

- `o2n_engine.py`: command engine used by the upstream desktop app for
  doctor/build/pack/copy operations.
- `o2n_fetch.py`: download/install helper for toolkit pieces.

## Rules

- Never commit generated packs, keys, dumps or game data.
- Outputs derive from user dumps; warn in docs not to share them.
- Keep tools deterministic where possible (same dump + same tool versions
  produce reproducible files) and resumable for long runs.
- See `docs/usage.md` and `docs/romfs.md` for exact command lines.
