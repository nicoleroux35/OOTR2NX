# Complete Guide — OOTR2NX: Zelda: Ocarina of Time (Switch 2) on Switch 1

**OOTR2NX** is the ready-to-use portable package to install and run *Zelda: Ocarina of Time* (Switch 2 dump, update `131072`) on a Switch 1 with the Ounce2NX fork (`oot-test` profile, EVT204 + audit fixes).

Package location:

```text
C:\path\to\OOTR2NX-Portable\
```

> **Legal / sharing**
> - Only use a `.nup` dump and `prod.keys` from your own console and games you own.
> - Never share generated files (NSP, `shaders.pack`, `movies.pack`, `romfs.o2n-image`, logs) or your keys/dump.
> - This guide is not affiliated with Nintendo or the Ounce2NX authors.

---

## 1. Package contents

```text
C:\path\to\Ounce2NX\
  prod.keys
  ocarina-dump\
    updates\131072\{exefs, romfs, romfs.o2n-image}
  The Legend of Zelda Ocarina of Time Switch 2 NUP Base Game\
    ...\The Legend of Zelda Ocarina of Time [0400486024DEC000][v131072].nup
  OOTR2NX-Portable\
    OOTR2NX\                    portable application (GUI + command line)
      OOTR2NX.bat               Windows launcher
      OOTR2NX.sh                Linux launcher
      payload\                  Python, runtime, NSP tools, shader/RomFS tools
        OOTR2NX-main\           bundled source repository and runtime build
          games\oot-test\       EVT204 profile
          build\                o2n-game.nso, o2n-game.npdm, build logs
    output\                     outputs and packs
      titles\Zelda Ocarina of Time.nsp
      game.ini
      packs\{shaders.pack, shaders.gsfold, shaders.uam.json, movies.pack}
    COMPLETE-GUIDE.md
    COMPLETE-TUTORIAL.md
    README.txt
```

The original dump is never modified.

---

## 2. What is already ready on this PC

- **Runtime**: build `7ba822e8023de567`, compiled without warnings, with the EVT204 audit fixes:
  - 40 MiB mesh ring created when the first game queue is created, and retry limited to at most once every 250 ms on failure;
  - oldest prefetched shaders evicted when the runtime heap is full instead of skipping the read;
  - throttled logging of `GPU arena` failures.
- **Profile `games/oot-test/profile.ini`**:
  - title name: `Zelda Ocarina of Time` (no suffix);
  - `title_id = <title_id from profile.ini>`, `version = 131072`;
  - `memory_game_budget_mib = 1792`;
  - `gpu_map_quick = on`;
  - `shader_prefetch_mib = 64`;
  - `render = 960x540`, `dynamic_floor = 768x432`, `texture_size = 256`.
- **Embedded repository**: `OOTR2NX-Portable\OOTR2NX\payload\OOTR2NX-main` (source, tools, profile, runtime build, NSP build and prepared ZBIC main). The application needs no repository path.
- **Installable NSP**: `OOTR2NX-Portable\output\titles\Zelda Ocarina of Time.nsp` (~1.77 MB), also built in the embedded repository at `payload\OOTR2NX-main\build\games\Zelda Ocarina of Time.nsp`.
- **Ready `game.ini`**: `OOTR2NX-Portable\output\game.ini` (~13 KB, already generated from the profile).
- **Packs already built**:
  - `output\packs\shaders.pack` (+ `shaders.gsfold`, `shaders.uam.json`);
  - `output\packs\movies.pack`;
  - RomFS image: `ocarina-dump\updates\131072\romfs.o2n-image\0..4` (~17.49 GiB).

Rebuilding shaders, movies or the RomFS image is **not required** to install this version.

---

## 3. Launch OOTR2NX

### Windows

Double-click:

```text
C:\path\to\OOTR2NX-Portable\OOTR2NX\OOTR2NX.bat
```

### Linux

```bash
bash /path/to/OOTR2NX-Portable/OOTR2NX/OOTR2NX.sh
```

### Application fields

If a field is not auto-detected, click **Browse** and choose:

The `OOTR2NX-main` repository is bundled inside `OOTR2NX\payload\OOTR2NX-main`; there is no repository path to enter.

| Field | Path |
|---|---|
| `.nup` file | `...\The Legend of Zelda Ocarina of Time [0400486024DEC000][v131072].nup` |
| `prod.keys` | `C:\path\to\Ounce2NX\prod.keys` |
| Output folder | `C:\path\to\OOTR2NX-Portable\output` |
| Dump folder | `C:\path\to\Ounce2NX\ocarina-dump` |
| Destination | SD card (`D:\` or detected drive) or Switch FTP |

- **Check environment** verifies files, payload and destination.
- **Run all** runs the whole pipeline; already completed steps are skipped automatically.
- **Clean/replace incompatible legacy Ounce2NX files** removes old versions on the target without touching save data.
- Settings are saved in `%APPDATA%\OOTR2NX\config.json` (Windows) or `~/.config/ootr2nx/config.json` (Linux).

The long steps, if they have to be rebuilt, are: shaders ~3 h, movies ~30–45 min, RomFS image ~2 h 35 (4 cores / 8 threads).

---

## 4. Quick installation on the Switch

This procedure is enough when packs and the RomFS image are already on the SD card.

### 4.1 Copy the two updated files

On the SD card (`D:` — adjust to your drive letter):

```powershell
$src = 'C:\path\to\OOTR2NX-Portable\output'
$sd  = 'D:\switch\ounce2nx'

Copy-Item "$src\titles\Zelda Ocarina of Time.nsp" "$sd\install\" -Force
Copy-Item "$src\game.ini" "$sd\games\oot-test\game.ini" -Force
```

Delete the old `Zelda Ocarina of Time (Teste).nsp` file if it is still in `\switch\ounce2nx\install\`.

### 4.2 Install on the Switch

1. Eject the SD card cleanly from the PC, then put it back in the Switch.
2. Open DBI, Goldleaf or Tinfoil.
3. Install `/switch/ounce2nx/install/Zelda Ocarina of Time.nsp`.
   - Without Atmosphère **signature patches**, installation stays stuck on "checking".
   - `title_id` is `<title_id from profile.ini>`: updating keeps existing saves for this title.
4. Go back to the home screen and launch **Zelda Ocarina of Time**.

Do not delete or move saves, `shaders.pack`, `movies.pack`, `exefs` or `romfs.o2n-image`.

---

## 5. Expected SD card layout

```text
D:\switch\ounce2nx\
  install\
    Zelda Ocarina of Time.nsp
  games\oot-test\
    game.ini
    shaders.pack
    shaders.gsfold
    shaders.uam.json
    movies.pack
    updates\131072\
      exefs\
        main              <- prepared NSO (81,022,676 bytes), not the raw ZBIC main from the dump
        main.npdm
        rtld
        sdk
        subsdk0
      romfs\              <- MUST be an EMPTY folder
      romfs.o2n-image\
        0  1  2  3  4
```

Critical points:

- `romfs\` must stay **empty**: the runtime serves the `romfs.o2n-image` image instead.
- Do not copy an old `romfs.o2n-pack`.
- Do not rename parts `0..4` (each is under 4 GiB for FAT32).
- `shaders.fix.pack` is optional; it is built later from shaders dumped by the console (`logs/shader-dumps`, `logs/shaders-missing.txt`).

---

## 6. Rebuilding only what changed

| What changed | What to redo |
|---|---|
| Runtime code (`src/runtime`, `src/common`, etc.) | Rebuild the bundled `payload\OOTR2NX-main` repository, then rebuild the NSP and copy it to the SD card. No need to rebuild shaders, movies or the RomFS image. |
| Profile / patches / options (`games/oot-test`) | Regenerate `game.ini` and copy it to the SD card; rebuild the NSP only if the name, patches or title change. |
| UAM / translator / shaders | Run `o2n_shbuild.py` again (resume per shader), then copy the shader pack. |
| New dump / update | Re-extract the `.nup`, verify the `module_id` values, rebuild shaders + movies + RomFS image. |

### 6.1 Rebuild the runtime (MSYS2 + Windows devkitPro)

```bash
export DEVKITPRO=/c/devkitPro
export DEVKITARM=/c/devkitPro/devkitARM
export DEVKITA64=/c/devkitPro/devkitA64
export PATH=/c/devkitPro/tools/bin:/c/devkitPro/devkitA64/bin:$PATH
cd /c/path/to/Ounce2NX/OOTR2NX-Portable/OOTR2NX/payload/OOTR2NX-main
make -C app FRONT=game -j6
```

Outputs: `OOTR2NX\payload\OOTR2NX-main\build\o2n-game.nso` and `o2n-game.npdm`. The build ID is added to `private\runtime-builds.txt`.

### 6.2 Regenerate `game.ini`

```powershell
$py = 'C:\path\to\OOTR2NX-Portable\OOTR2NX\payload\python-win\python.exe'
$repo = 'C:\path\to\OOTR2NX-Portable\OOTR2NX\payload\OOTR2NX-main'
$out = 'C:\path\to\OOTR2NX-Portable\output'
& $py -I "$repo\scripts\sdftp.py" write-ini "$repo\games\oot-test" "$out\game.ini"
```

### 6.3 Rebuild the NSP

The simplest way is to launch **OOTR2NX** and click **Run all**: the application copies the required tools from its payload and rebuilds the NSP if the runtime is newer.

The NSP is then produced in `OOTR2NX\payload\OOTR2NX-main\build\games\Zelda Ocarina of Time.nsp`. Copy it to `output\titles\Zelda Ocarina of Time.nsp` (or directly to the SD card).

---

## 7. Troubleshooting

| Symptom | Likely cause / solution |
|---|---|
| NSP stuck on "checking" | Missing or outdated Atmosphère signature patches. |
| Game does not start / immediate crash | Check that `romfs\` is empty, `romfs.o2n-image\0..4` are complete, `exefs\main` is 81,022,676 bytes, `shaders.pack` is in `games\oot-test\`. Fetch the logs. |
| Black screen | `shaders.pack` missing or incomplete; also check `shaders.gsfold` and `shaders.uam.json`. |
| Out of memory / in-game crash | Make sure the `romfs.o2n-image` image is used (no old `romfs.o2n-pack`), keep `texture_size = 256` and default settings. |
| Game asks for shaders / missing effects | Build `shaders.fix.pack` from the console dumps (`logs/shader-dumps`, `logs/shaders-missing.txt`). |
| Slow on battery | Known fork behavior; prefer dock/charger or overclocking, or lower `render` in the settings. |
| Mixed versions | Delete the old `games\ocarina` folder and old NSPs; do not mix with `oot-test`. |

### Fetching logs

From the SD card:

```text
D:\switch\ounce2nx\games\oot-test\logs\last.log
D:\switch\ounce2nx\games\oot-test\logs\last-summary.txt
```

Over FTP (DBI):

```powershell
$env:O2N_FTP_HOST = '192.168.x.x'   # Switch IP
$env:O2N_FTP_PORT = '5000'
$env:O2N_FTP_USER = 'anonymous'      # adjust if needed
$env:O2N_FTP_PASS = ''
& 'C:\path\to\OOTR2NX-Portable\OOTR2NX\payload\python-win\python.exe' `
  -I 'C:\path\to\OOTR2NX-Portable\OOTR2NX\payload\OOTR2NX-main\scripts\sdftp.py' `
  pull-logs --game oot-test
```

### Checking the fixes after a test

In the new `last.log`, check in particular:

- `GPU arena: SetHeapSize ... failed` and `deko3d allocation of 0x2800000 bytes failed`: they should disappear or become rare;
- `mesh draw ... skipped`: no more burst of skipped mesh draws during loading;
- `queue 1: mesh draw ring, 40 MiB`: should appear near the start of the session;
- `GPU map of new memory waited`: should decrease thanks to `gpu_map_quick = on`;
- `game memory: budget 1792 MiB`: confirms the new budget;
- `shader prefetch ... left out for the runtime heap's room`: should decrease thanks to eviction.

---

## 8. Quick summary

1. Copy `output\titles\Zelda Ocarina of Time.nsp` and `output\game.ini` to the SD card.
2. Install the NSP on the Switch with DBI/Goldleaf/Tinfoil.
3. Launch **Zelda Ocarina of Time** and test a scene change (Hyrule Field → market → warp).
4. Fetch `last.log` and `last-summary.txt` to compare measurements.

## 9. Additional documentation

- `OOTR2NX\DEVELOPER.md` — portable application architecture and extension guide.
- `payload\OOTR2NX-main\docs\README.md` — complete documentation index.
- `docs\architecture.md` — runtime/system architecture.
- `docs\testing.md` — build, test, smoke-check and console validation procedures.
- `docs\audit-2026-12-19.md` — measured performance/memory audit and expected gains.
- `docs\troubleshooting.md` — consolidated troubleshooting.
- `docs\glossary.md` — terms and acronyms.
- `docs\engine-switches.md` — full list of profile/runtime switches.

Have fun!
