# Complete Tutorial — OOTR2NX Step by Step

This tutorial explains how to use the **OOTR2NX** portable package for *Zelda: Ocarina of Time* (Switch 2 dump, update `131072`) on a Switch 1 with Atmosphère and signature patches.

> Never share: `prod.keys`, `.nup` dump, generated NSP, `shaders.pack`, `movies.pack`, `romfs.o2n-image`, game logs. Use files from your own console.

---

## 0. What you need

### Console

- Switch 1 with Atmosphère, signature patches and an NSP installer (DBI, Goldleaf, Tinfoil...).
- FAT32 SD card (64 GB recommended).
- Charger/dock recommended for better performance; the fork is still experimental on battery.

### PC

- Windows 11 (the portable package runs without installation) or Linux.
- These files, already present on this PC:

```text
Package : C:\path\to\OOTR2NX-Portable
Repo    : C:\path\to\OOTR2NX-Portable\OOTR2NX\payload\OOTR2NX-main
Keys    : C:\path\to\Ounce2NX\prod.keys
Dump    : C:\path\to\Ounce2NX\ocarina-dump
NUP     : C:\path\to\Ounce2NX\The Legend of Zelda Ocarina of Time Switch 2 NUP Base Game\The Legend of Zelda Ocarina of Time Switch 2 NUP Base Game\The Legend of Zelda Ocarina of Time [0400486024DEC000][v131072].nup
```

The `ocarina-dump` folder contains the extracted update `131072` (`exefs`, `romfs`) and the trimmed image `romfs.o2n-image`.

---

## 1. Check the package layout

```text
C:\path\to\OOTR2NX-Portable\
  OOTR2NX\                    portable application
    OOTR2NX.bat
    OOTR2NX.sh
    o2n_auto.py
    payload\                  Python + runtime + tools
      OOTR2NX-main\           bundled repository and build
        games\oot-test\
        build\o2n-game.nso
        build\o2n-game.npdm
  output\
    titles\Zelda Ocarina of Time.nsp
    game.ini
    packs\shaders.pack
    packs\shaders.gsfold
    packs\shaders.uam.json
    packs\movies.pack
  COMPLETE-GUIDE.md
  COMPLETE-TUTORIAL.md
  README.txt
```

State of the bundled `payload\OOTR2NX-main\games\oot-test\profile.ini`:

- `name = Zelda Ocarina of Time`
- `folder = oot-test`
- `title_id = <title_id from profile.ini>` (keep it for your saves)
- `version = 131072`
- `memory_game_budget_mib = 1792`
- `gpu_map_quick = on`
- `shader_prefetch_mib = 64`

Compiled runtime: build `7ba822e8023de567`, with the EVT204 audit fixes.

---

## 2. Launch OOTR2NX

### Windows

Double-click:

```text
C:\path\to\OOTR2NX-Portable\OOTR2NX\OOTR2NX.bat
```

### Linux

```bash
bash /path/to/OOTR2NX-Portable/OOTR2NX/OOTR2NX.sh
```

### Check the fields

The `OOTR2NX-main` repository is bundled inside `OOTR2NX\payload\OOTR2NX-main`; there is no repository path to enter.

If a field is not detected automatically, click **Browse**:

| Field | Value to choose |
|---|---|
| `.nup` file | `...\The Legend of Zelda Ocarina of Time [0400486024DEC000][v131072].nup` |
| `prod.keys` | `C:\path\to\Ounce2NX\prod.keys` |
| Output folder | `C:\path\to\OOTR2NX-Portable\output` |
| Dump folder | `C:\path\to\Ounce2NX\ocarina-dump` |
| SD card | drive letter (e.g. `D:\`) or Refresh button |
| FTP Switch | Switch IP, port `5000`, user/password if needed |

Click **Check environment**. The important lines should read:

- `Bundled repo` : OK
- `oot-test profile` : OK
- `Runtime NSO` : OK
- `NSP` : OK
- `Native Windows payload (no WSL)` : COMPLETE
- `shaders.pack`, `movies.pack`, `image RomFS` : OK

> If `NUP` or `prod.keys` show "(not set)", that is not blocking: select them with **Browse**, then click **Check environment** again.

---

## 3. What "Run all" does

The application runs the steps in order and automatically skips those already done:

1. extracts the `.nup` into the dump folder (if missing);
2. checks the dump `module_id` values against `games/oot-test/profile.ini`;
3. writes `games/oot-test/local.ini` and `.env` in the bundled `payload\OOTR2NX-main`;
4. builds the runtime/NSP with the icon and title metadata;
5. extracts, translates and compiles shaders (`shaders.pack`, `shaders.gsfold`, `shaders.uam.json`);
6. re-encodes movies (`movies.pack`);
7. prepares the trimmed RomFS image (`romfs.o2n-image\0..4`);
8. generates `game.ini`;
9. prepares the ZBIC `main` for Switch 1;
10. copies and SHA-256 verifies files on the SD card or Switch, with optional cleanup of incompatible legacy files.

Indicative durations if everything has to be rebuilt (4 cores / 8 threads):

- NUP extraction: a few minutes;
- runtime + NSP: ~1 min;
- shaders: ~3 h;
- movies: ~30–45 min;
- RomFS image: ~2 h 35;
- SD card copy: ~15 min for ~18.7 GiB.

Here shaders, movies, the RomFS image and the NSP are already built: running **Run all** again only rebuilds what is missing or newer.

---

## 4. Quick installation (ready version)

### 4.1 Copy to the SD card

Insert the SD card into the PC, then in PowerShell (adjust `D:` if needed):

```powershell
$src = 'C:\path\to\OOTR2NX-Portable\output'
$sd  = 'D:\switch\ounce2nx'

Copy-Item "$src\titles\Zelda Ocarina of Time.nsp" "$sd\install\" -Force
Copy-Item "$src\game.ini" "$sd\games\oot-test\game.ini" -Force
```

Delete the old `Zelda Ocarina of Time (Teste).nsp` file if it is still present in `D:\switch\ounce2nx\install\`.

Do not copy shaders, movies, exefs or the RomFS image again if they are already on the card.

### 4.2 Install on the Switch

1. Eject the SD card cleanly, then put it back in the Switch.
2. Open DBI, Goldleaf or Tinfoil.
3. Install `/switch/ounce2nx/install/Zelda Ocarina of Time.nsp`.
   - Signature patches are required, otherwise installation stays on "checking".
   - `title_id` does not change: saves are preserved.
4. Go back to the home screen and launch **Zelda Ocarina of Time**.

### 4.3 Final layout on the card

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
        main              <- 81,022,676 bytes (prepared NSO)
        main.npdm
        rtld
        sdk
        subsdk0
      romfs\              <- must be empty
      romfs.o2n-image\
        0  1  2  3  4
```

---

## 5. First launch and verification

1. Launch the game and start a new game.
2. Play for a few minutes through Hyrule Field, the market, then a zone change or warp.
3. Check:
   - no multi-second pauses during scene loads;
   - no missing meshes/foliage/objects and no white/black shapes;
   - no crash or freeze;
   - saves work normally.

Default settings come from `game.ini`: scene resolution `960x540` (internal 3D render `427x240`), dynamic floor `768x432`, textures `256`.

---

## 6. Fetching logs

### From the SD card

Copy:

```text
D:\switch\ounce2nx\games\oot-test\logs\last.log
D:\switch\ounce2nx\games\oot-test\logs\last-summary.txt
```

### Over FTP

```powershell
$env:O2N_FTP_HOST = '192.168.x.x'
$env:O2N_FTP_PORT = '5000'
$py = 'C:\path\to\OOTR2NX-Portable\OOTR2NX\payload\python-win\python.exe'
$script = 'C:\path\to\OOTR2NX-Portable\OOTR2NX\payload\OOTR2NX-main\scripts\sdftp.py'
& $py -I $script pull-logs --game oot-test
```

### Things to check in the new `last.log`

- `GPU arena: SetHeapSize ... failed` and `deko3d allocation of 0x2800000 bytes failed`: no more burst of failures during loading;
- `mesh draw ... skipped`: no more mass-skipped mesh draws;
- `queue 1: mesh draw ring, 40 MiB`: present near the start;
- `GPU map of new memory waited`: fewer and shorter waits;
- `game memory: budget 1792 MiB`: new budget active;
- `shader prefetch ... left out for the runtime heap's room`: fewer abandoned reads;
- frames of 100 ms or more: compare their count and total duration.

---

## 7. Manual rebuilds (if needed)

### 7.1 Rebuild the runtime

With MSYS2 and Windows devkitPro:

```bash
export DEVKITPRO=/c/devkitPro
export DEVKITARM=/c/devkitPro/devkitARM
export DEVKITA64=/c/devkitPro/devkitA64
export PATH=/c/devkitPro/tools/bin:/c/devkitPro/devkitA64/bin:$PATH
cd /c/path/to/Ounce2NX/OOTR2NX-Portable/OOTR2NX/payload/OOTR2NX-main
make -C app FRONT=game -j6
```

Outputs: `build\o2n-game.nso` and `build\o2n-game.npdm`. The build ID is added to `private\runtime-builds.txt`.

### 7.2 Regenerate `game.ini`

```powershell
$py = 'C:\path\to\OOTR2NX-Portable\OOTR2NX\payload\python-win\python.exe'
$repo = 'C:\path\to\OOTR2NX-Portable\OOTR2NX\payload\OOTR2NX-main'
$out = 'C:\path\to\OOTR2NX-Portable\output'
& $py -I "$repo\scripts\sdftp.py" write-ini "$repo\games\oot-test" "$out\game.ini"
```

### 7.3 Rebuild the NSP

Launch **OOTR2NX** and click **Run all**: the application prepares the tools in `payload\OOTR2NX-main\external\bin` and rebuilds the NSP if the runtime changed. The NSP is written to:

```text
OOTR2NX\payload\OOTR2NX-main\build\games\Zelda Ocarina of Time.nsp
```

Then copy it to `output\titles\Zelda Ocarina of Time.nsp` or directly to the SD card.

### 7.4 Rebuild shaders or the RomFS image

These steps are only needed for a new dump, a new update or modified packs. Use **Run all** in OOTR2NX; the application resumes interrupted steps.

---

## 8. Troubleshooting

| Problem | Solution |
|---|---|
| NSP stuck on "checking" | Update Atmosphère and signature patches. |
| Game does not start | Check that `romfs\` is empty, `romfs.o2n-image\0..4` exist, `exefs\main` is 81,022,676 bytes, `shaders.pack` is in `games\oot-test\`. |
| Black screen | Check `shaders.pack`, `shaders.gsfold`, `shaders.uam.json`. |
| Out of memory / crash | Make sure the `romfs.o2n-image` image is used (no `romfs.o2n-pack`), keep `texture_size = 256` and default settings. |
| Missing effects or shaders | Build `shaders.fix.pack` later from the console dumps (`logs/shader-dumps`, `logs/shaders-missing.txt`). |
| Slow on battery | Use dock/charger, enable overclocking or lower `render` in the settings. |
| Old version | Delete the old `games\ocarina` folder, old NSPs and `memory-pack.bin`; do not mix with `oot-test`. |

---

## 9. Ultra-short summary

1. Open `OOTR2NX-Portable\OOTR2NX\OOTR2NX.bat` (or `OOTR2NX.sh`) if you need to rebuild or copy files.
2. For a quick update: copy `output\titles\Zelda Ocarina of Time.nsp` and `output\game.ini` to the SD card.
3. Install the NSP on the Switch, launch **Zelda Ocarina of Time**, test a zone load.
4. Fetch `last.log` and `last-summary.txt`.

## 10. Additional documentation

- `OOTR2NX\DEVELOPER.md` — portable application architecture and extension guide.
- `payload\OOTR2NX-main\docs\README.md` — documentation index for the embedded repository.
- `docs\architecture.md`, `docs\testing.md`, `docs\audit-2026-12-19.md`, `docs\troubleshooting.md`, `docs\glossary.md`, `docs\engine-switches.md`.

Have fun!
