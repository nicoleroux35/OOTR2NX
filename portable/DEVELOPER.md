# OOTR2NX developer guide

`OOTR2NX` is the portable Windows/Linux orchestrator in `portable/` of this
source repository (deployed as `OOTR2NX/` in a release bundle). It wraps the
embedded Ounce2NX repository (`payload/OOTR2NX-main`) and the tools in
`payload/` behind one graphical/CLI workflow. This document maps the code so
changes remain safe.

> **Source layout vs release bundle:** in the repository the runtime/fork is
> the root and this app's files are in `portable/`; the app does not run
> directly from the source checkout until assembled with a `payload/` folder
> containing the embedded repo, bundled Python and tools. Runtime payloads and
> generated files are excluded from Git by `.gitignore`.

## Files

| Path | Role |
|---|---|
| `OOTR2NX.bat` | Windows launcher: finds bundled `payload\python-win\python.exe` (or a system Python) and runs `o2n_auto.py` with arguments; pauses on error. |
| `OOTR2NX.sh` | Linux launcher: runs `o2n_auto.py` with `python3`/`python`. |
| `o2n_auto.py` | Main application: config, detection, pipeline (12 steps), environment report, CLI, Tk GUI. |
| `o2n_auto_push.py` | Subprocess helper for `step_push`: reads a temporary job JSON, opens the SD/FTP/USB card via embedded `scripts/o2n_card.py`, removes/prunes/empties paths, copies files and emits `@@PROGRESS`/`@@DONE`/`@@ERROR` lines. |
| `assets/icon.jpg` | 256×256 baseline JPEG icon embedded into the built NSP and shown by the app. |
| `payload/python-win/` | Bundled Python 3.14 for Windows (tkinter, numpy, lz4, zstandard). |
| `payload/runtime/` | Prebuilt runtime fallback (`o2n-game.nso`, `o2n-game.npdm`, build `7ba822e8023de567`). |
| `payload/bin/win/`, `payload/bin/linux/` | NSP tools (`hacbrewpack`, `nacptool`, `npdmtool`), `astcenc`, RomFS image tool, ffmpeg/ffprobe (Windows), helper DLLs. |
| `payload/xlate-win/`, `payload/xlate-linux/` | Self-contained shader translator runtime. |
| `payload/OOTR2NX-main/` | Embedded source repository: profile, patches, scripts, tools, runtime source, built runtime and `build/` workspace. Do not ask the user for its path. |
| `README.md` | User-facing app documentation. |
| `DEVELOPER.md` | This file. |

## Runtime paths and defaults

At import time (`o2n_auto.py`):

```python
HERE = Path(__file__).resolve().parent
BUNDLED_REPO = HERE / "payload" / "OOTR2NX-main"
```

- **Repository**: `default_config()` uses `BUNDLED_REPO` when
  `games/oot-test/profile.ini` exists; `load_config()` forces it after reading
  a saved config so an old path cannot break a moved package. There is no GUI
  field for the repository. CLI `--repo` still exists for development override,
  but the portable package never needs it.
- **Output**: defaults to `HERE.parent / "output"` (the `output/` beside the
  `OOTR2NX/` folder).
- **Dump**: checks `HERE.parent.parent / "ocarina-dump"` (the portable parent
  folder) and `HERE.parent / "ocarina-dump"`; falls back to `<out>/dump`.
- **NUP**: searches `HERE.parent` and `HERE.parent.parent` recursively (depth
  3) for a single `*.nup`.
- **Keys**: checks `prod.keys` directly in those two folders, then searches
  (depth 2).
- **SD target**: Windows enumerates removable drives (`GetDriveTypeW == 2`);
  Linux scans `/media/<user>`, `run/media/<user>`, `/media`, `/mnt`.
- **Config file**: `%APPDATA%\OOTR2NX\config.json` on Windows,
  `~/.config/ootr2nx/config.json` on Linux.

## `o2n_auto.py` structure

### Configuration section

- `config_dir()`, `config_file()`: per-user config location.
- `_find_files(root, name, max_depth)`: pruned walk excluding `.git`,
  `external`, `third_party`, `build`, console/system folders.
- `_find_removable_windows()` / `_find_removable_linux()` /
  `detect_removable()`: destination drive discovery.
- `default_config()` / `load_config()` / `save_config()`: default detection,
  JSON persistence and forced bundled repo path.

### Process helpers

- `wsl_path()` / `msys_path()`: Windows ↔ WSL/MSYS path conversion.
- `sha256_file()`: streaming hash filter for cached SHA-256 checks and file
  verification.
- `Cancelled`: control exception for **Stop**.
- `Runner`: runs a process with merged stdout/stderr, streams lines to a
  callback/parser, optionally hides console (`CREATE_NO_WINDOW`), and kills
  process trees on cancellation (`taskkill /F /T` on Windows, `kill` on Unix).
  `Runner.wsl(script, ...)` runs `wsl.exe -d <distro> -- bash -lc <script>`.

### Pipeline

`Pipeline.__init__(cfg, runner, log, progress)`:
- resolves paths (`repo`, `out`, `dump`, `packs = out/packs`,
  `work = out/work`, `profile_dir = repo/games/oot-test`, update paths);
- chooses backend: `native_win` when on Windows and `_payload_win_ready()`
  passes, else `use_wsl` on Windows, else native Python/Linux;
- sets parallel defaults `jobs=6`, `mem_gib=6`.

Backend helpers:
- `_payload_win_ready()`: validates all required Windows payload files.
- `native_env()`: prepends `payload/bin/win` to `PATH`, sets `O2N_BIN_DIR`
  and `O2N_TEXCONV`, and adds bundled `site-packages` to `PYTHONPATH`.
- `emit(frac, text)`: maps step-local progress to global progress.
- `wsl_home()`, `wsl_ping()`, `wsl_test()`, `_init_wsl_paths()`: WSL probing
  and `$HOME/o2n-auto/{extract,shaders,romfs-prep}` work paths.
- `native_python()`, `run_native_py()`, `run_wsl_py()`, `run_linux_py()`:
  Python invocation helpers with repo cwd and environment.
- `_ensure_linux_python(packages)`: installs missing Python modules with
  `pip --user` in WSL or native Linux.
- `_ensure_linux_gui_deps(need_astc, need_numpy)`: checks/installs WSL/Linux
  Python packages and system libraries (`libzstd`, EGL); downloads `astcenc`
  if missing.

### Pipeline steps (`run_all()` order)

| # | Step / method | Behavior and skip condition |
|---:|---|---|
| 1 | `step_check_env` | Logs OS/backend/profile/output; fails if bundled `profile.ini` missing. |
| 2 | `step_extract_nup` | Skips if `updates/131072/exefs/main` and `romfs` exist. Runs `tools/host/o2n_nup.py extract --version 131072`; retries under WSL/with zstd install if needed. |
| 3 | `step_check_dump` | Runs a small Python import of `scripts/o2n_profile.py` and `dump_mismatch()`; fails on wrong version/module IDs. |
| 4 | `step_config_fork` | Writes `games/oot-test/local.ini` (exefs, packs, icon) and repo `.env` (`O2N_KEYS`, `O2N_HACBREWPACK`, empty `O2N_OUTPUT`). |
| 5 | `step_runtime_nsp` | Copies NSP tools from payload to embedded `external/bin` if missing; `_ensure_runtime()` uses existing `build/o2n-game.nso` or copies `payload/runtime` fallback (or compiles via devkitPro/MSYS2); builds NSP with `scripts/pack-game.py pack games/oot-test` when missing/older than runtime/icon. |
| 6 | `step_extract_shaders` | Skips if `output/packs/shaders.pack` exists (>100 KB) or extraction output has `shaders.tsv`. Extracts with `tools/shaders/o2n_shextract.py`. |
| 7 | `step_shaders` | Skips if `shaders.pack` exists. Runs `tools/shaders/o2n_shbuild.py --profile games/oot-test --pack ... --uam ... --xlate ...` with parsed `compiled N of M` progress. Resume-friendly. |
| 8 | `step_movies` | Skips if `movies.pack` exists. Finds `ffmpeg`/`ffprobe` (`cfg["ffmpeg_dir"]`, PATH, payload folders, common Windows paths), runs `tools/host/o2n_movies.py --max 1280x720 --fps 30`, copies `movies.pack` to `out/packs`. |
| 9 | `step_romfs` | Skips if `image_ok()` (image part `0` exists with magic). Native Windows uses `payload/bin/win/o2n_romfs_image.exe`; WSL/Linux builds `build/host/o2n_romfs_image` with `cc` if needed and runs `tools/romfs-prep/o2n_romfs_prep.py all --profile games/oot-test ... -j 4`. |
| 10 | `step_gameini` | Runs `scripts/sdftp.py write-ini games/oot-test <out>/game.ini`. |
| 11 | `step_main` | Skips if `build/prepared-exefs/<sha256>/main` exists. Runs `tools/host/o2n_zbic.py prepared_path(exefs/main)` via native Python/WSL/Linux to produce the Switch 1-readable `main`. |
| 12 | `step_push` | Builds a temporary JSON job; selects destination (`sd`, `ftp`, `usb`); includes `game.ini`, shader/movie packs, NSP (`repo/build/games/Zelda Ocarina of Time.nsp`), prepared `main`, other exefs files, RomFS image parts and optional settings app; optional legacy cleanup; runs `o2n_auto_push.py` and parses progress/error markers. |

`run_all()` catches nothing itself; `run_cli`/GUI worker handle `Cancelled`
and exceptions. Step progress is divided evenly across the 12 steps.

### Environment report / CLI / GUI

- `env_report(cfg)`: builds the multiline status used by `--check-env` and the
  GUI; checks inputs, bundled repo/profile/runtime/NSP, payload tools per OS,
  packs, RomFS image, native payload completeness, bundled Python imports and
  WSL fallback availability.
- `run_cli(cfg, check_only)`: prints `env_report` or runs the pipeline with
  plain print logging.
- `launch_gui()`: Tkinter window (title `OOTR2NX 1.0 - Zelda Ocarina of Time
  (Switch 2 -> Switch 1)`) with:
  - inputs: `.nup`, `prod.keys`, output folder, extracted dump folder
    (auto-detected, no repository row);
  - destination: SD card, FTP (IP/port/user/password), USB/MTP (Linux);
  - legacy cleanup checkbox;
  - advanced: optional ffmpeg folder, shader jobs, memory GiB;
  - buttons: **Run all**, **Stop**, **Check environment**, **Save settings**;
  - progress bar, status label, scrolling log; background worker thread sends
    events via `queue.Queue`; `root.after(120, poll)` drains them on UI thread.
- `main(argv)`: parses `--cli`, `--gui`, `--check-env`, `--nup`, `--keys`,
  `--repo` (development override), `--out`, `--dump`, `--sd`, `--mode`,
  `--ftp-*`, `--clean`/`--no-clean`, `--ffmpeg`, `--jobs`, `--mem-gib`,
  `--wsl-distro`, `--save-config`. Default entry is GUI if Tkinter is
  available, otherwise CLI.

## `o2n_auto_push.py`

- Input: `<job.json>` with keys `repo`, `via`, `dirs`, `empty_dirs`, `remove`,
  `prune` (`{path, keep}`), `files` (`{src, dst, full?}`).
- Imports `o2n_card` from embedded repo `scripts/`, opens card (`ftp`, `usb`,
  or filesystem path), removes/prunes/empties, creates directories, checks
  total bytes, copies files with progress (target `@@PROGRESS done total`),
  prints `@@DONE`, closes card, reports errors as `@@ERROR`.
- Output is parsed by `Pipeline.step_push`.

## Adding or changing a step

1. Add a method `step_<name>(self)` to `Pipeline`, call `self.log` / `self.emit`
   for messages/progress, and raise `RuntimeError` with an actionable message
   on failure.
2. Insert it in the `steps` list in `run_all()` with a short English label.
   Choose a skip check (idempotent) before doing expensive work.
3. Make it work in both native Windows and WSL/Linux paths (use `self.repo`,
   `self.work`, `self.out`, `self.packs`; do not hard-code user paths).
4. If it needs a new tool, add it under `payload/` and to
   `_payload_win_ready()` / `env_report()` where appropriate.
5. Update `README.md`, `README.txt`, `COMPLETE-GUIDE.md`,
   `COMPLETE-TUTORIAL.md`, and `docs/testing.md`.

## Changing configuration or UI

- New user setting: add key to `default_config()`/`collect()`, GUI control in
  `launch_gui()`, and CLI option in `main()`; keep saved-config compatibility.
- Keep UI/log strings in English and avoid Unicode glyphs in `.bat`/plain
  output where console encoding may mangle them.
- Never log key material or dump contents; `.env` stores paths only.

## Rebuilding and testing

- Runtime rebuild: see `docs/building.md` and `docs/testing.md`; embedded
  repository path is `OOTR2NX/payload/OOTR2NX-main`.
- NSP rebuild: **Run all** or manual `pack-game.py pack games/oot-test` with
  `O2N_KEYS`; output `OOTR2NX/payload/OOTR2NX-main/build/games/Zelda Ocarina of
  Time.nsp`.
- Smoke check: `o2n_auto.py --check-env` (expects all OK lines) and
  `o2n_auto.py --help`.
- Python syntax check: `ast.parse` or `python -m py_compile` (remove generated
  `__pycache__` before distributing).
- Full CLI run without SD card should build missing NSP/main and fail only at
  `Copy to SD card/Switch` with `ERROR: SD card not found`; this is a useful
  dry-run of all local steps.

## Output and secret handling

- `output/packs`, `output/titles`, `output/game.ini` and the embedded
  repository's `build/games`, `build/prepared-exefs`, `games/oot-test/local.ini`
  and `.env` contain machine-specific paths or generated/derived game data.
  Do not publish them; keep the "never share" rule in the docs.
- Deleting/replacing files on the target is gated by `clean_old` (default on,
  confirmed in GUI, `--no-clean` in CLI) and limited to known legacy paths.
