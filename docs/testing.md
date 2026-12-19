# Testing and verification

Testing has five layers: syntax/build checks, host unit tests (development
checkout only), portable-package smoke checks, console validation, and log
comparison for performance regressions.

## 1. Build checks

### Runtime cross-build (Windows devkitPro + MSYS2)

```bash
export DEVKITPRO=/c/devkitPro
export DEVKITARM=/c/devkitPro/devkitARM
export DEVKITA64=/c/devkitPro/devkitA64
export PATH=/c/devkitPro/tools/bin:/c/devkitPro/devkitA64/bin:$PATH
cd /c/path/to/OOTR2NX-Portable/OOTR2NX/payload/OOTR2NX-main
make -C app FRONT=game -j6
```

Expected: no compiler warnings for source files, and outputs
`build/o2n-game.nso` plus `build/o2n-game.npdm`. The new build ID is appended
to `private/runtime-builds.txt` by `scripts/runtime-build-id.sh`.

### App and Python tools syntax

```powershell
$py = 'C:\path\to\OOTR2NX-Portable\OOTR2NX\payload\python-win\python.exe'
& $py -I -c "import ast,pathlib; ast.parse(pathlib.Path(r'C:\path\to\OOTR2NX-Portable\OOTR2NX\o2n_auto.py').read_text(encoding='utf-8')); ast.parse(pathlib.Path(r'C:\path\to\OOTR2NX-Portable\OOTR2NX\o2n_auto_push.py').read_text(encoding='utf-8')); print('syntax ok')"
```

For the embedded repository tools, parse the modified Python files under
`payload/OOTR2NX-main/tools` and `scripts` the same way.

## 2. Host unit tests (development checkout)

The full development checkout carries a `tests/` directory (not included in
the portable embedded repository). With a host C compiler (`cc`), Python 3,
and optionally Unicorn / qemu / aarch64-linux-gnu-gcc for architecture tests:

```bash
cd <development-checkout>
python3 -I -m unittest discover -s tests -p "test_*.py" -v
```

The last audit run on the development checkout executed **151 tests: OK**
(126 passed, 25 skipped for unavailable host dependencies such as Unicorn,
qemu-aarch64 and the patched uam binary). Relevant suites include
`test_mesh_batch.py` (model-GPU verification of batched mesh draws),
`test_mesh_hidden.py`, `test_mesh_switches.py`, `test_config_switches.py`,
`test_rawflat.py` and `test_long_frames.py`.

## 3. Portable package smoke checks

```powershell
$py = 'C:\path\to\OOTR2NX-Portable\OOTR2NX\payload\python-win\python.exe'
$app = 'C:\path\to\OOTR2NX-Portable\OOTR2NX\o2n_auto.py'
& $py -I $app --help
& $py -I $app --check-env
```

`--check-env` must report `OK` for:

- `.nup` path and `prod.keys`;
- output folder and dump folder;
- `Bundled repo` and `oot-test profile`;
- `Runtime NSO`, `NSP`, `o2n-uam`, `o2n_xlate.dll`, `o2n_romfs_image`;
- `shaders.pack`, `movies.pack`, `image RomFS`;
- `Native Windows payload (no WSL): COMPLETE` and `Bundled Python: OK`.

Exercising the full pipeline without a connected SD card is useful too:
`o2n_auto.py --cli` should skip completed extraction/shader/movie/RomFS steps,
build NSP if needed, prepare the ZBIC main, and stop only at the final copy
step with `ERROR: SD card not found`. This verifies tool discovery, profile
validation, NSP packing and `o2n_zbic` without touching a console.

## 4. Console validation

1. Copy `output/titles/Zelda Ocarina of Time.nsp` and `output/game.ini` to the
   SD card (`/switch/ounce2nx/install/` and `/switch/ounce2nx/games/oot-test/`).
2. Install/update the NSP (DBI, Goldleaf, Tinfoil) with Atmosphère and
   signature patches.
3. Launch **Zelda Ocarina of Time** and test a representative route:
   - new game / existing save;
   - Hyrule Field → market/pot rooms → scene change or warp;
   - pause/resume, save, exit.
4. Watch for:
   - no multi-second pauses at scene changes;
   - no missing meshes, foliage, ivy, water, trees or white/black shapes;
   - no earlier-than-usual scene unloading/pop-in from the lower memory budget;
   - no crash or save failure.
5. Fetch logs:

```powershell
$env:O2N_FTP_HOST = '192.168.x.x'
$env:O2N_FTP_PORT = '5000'
& $py -I '<repo>\scripts\sdftp.py' pull-logs --game oot-test
```

or copy `switch/ounce2nx/games/oot-test/logs/last.log` and
`last-summary.txt` from the SD card.

## 5. Log checks for the audit fixes

| Log line | Expected after audit fixes |
|---|---|
| `GPU arena: SetHeapSize ... failed` | 0 or rare; no failure storm |
| `deko3d allocation of 0x2800000 bytes failed` | 0 |
| `mesh draw ... skipped` | no burst of skipped mesh draws |
| `queue 1: mesh draw ring, 40 MiB` | present near session start |
| `GPU map of new memory waited` | fewer/shorter waits (9 of 12 baseline waits fit `gpu_map_quick`) |
| `game memory: budget 1792 MiB` | confirms profile budget |
| `shader prefetch ... left out for the runtime heap's room` | fewer than the 75 baseline skips |
| `frame ... took ... ms` with 100 ms+ | compare count and sum against baseline (54 frames / 20,067 ms) |
| least free memory / `0 MiB free` | no 0 MiB events at scene transitions |

`scripts/pacing.py` and `scripts/runlines.py` summarize pacing and stalls:

```bash
python3 -I scripts/pacing.py path/to/last.log
python3 -I scripts/runlines.py path/to/last.log
```

## 6. Regression status

- Cross-build: clean, no warnings (build `7ba822e8023de567`).
- Host suite in development checkout: 151 tests, OK (25 skips).
- Portable pipeline: verified through NSP and ZBIC main generation; copy step
  requires an SD card/FTP target.
- Console performance/visual validation: **pending** (no console accessible
  during the audit). See [audit-2026-12-19.md](audit-2026-12-19.md).
