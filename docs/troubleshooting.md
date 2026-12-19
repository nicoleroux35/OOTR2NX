# Troubleshooting

This is the consolidated troubleshooting reference. User-facing quick guides
are at the portable package root (`README.txt`, `COMPLETE-GUIDE.md`,
`COMPLETE-TUTORIAL.md`); this page adds diagnostic detail for developers.

## Portable application (PC side)

Run the built-in checker first:

```powershell
$py = 'C:\path\to\OOTR2NX-Portable\OOTR2NX\payload\python-win\python.exe'
& $py -I 'C:\path\to\OOTR2NX-Portable\OOTR2NX\o2n_auto.py' --check-env
```

| Symptom | Cause / action |
|---|---|
| `NUP ... (not set) MISSING` | The `.nup` file was not found in the package or parent folder. Use **Browse** or `--nup`. |
| `prod.keys ... (not set) MISSING` | `prod.keys` is not beside the package or one level up. Use **Browse** or `--keys`. |
| `Dump folder ... MISSING` | Extract the `.nup` first or select the dump folder with `updates/131072`. |
| `Bundled repo : MISSING` | The payload is incomplete: `OOTR2NX\payload\OOTR2NX-main\games\oot-test\profile.ini` is missing. Re-extract the portable package. |
| `Bundled Python : error` | `payload\python-win` is missing/corrupted. Re-extract the package. |
| `Native Windows payload (no WSL): incomplete` | Missing tool(s) listed on the line. Re-extract the package; fallback WSL requires Ubuntu + devkitPro/tools as documented in `docs/building.md`. |
| `o2n-uam` / `o2n_xlate.dll` / `o2n_romfs_image` missing | Payload incomplete for the current OS; re-extract. On Linux the RomFS writer is built on demand with a C compiler. |
| `ERROR: SD card not found` | No SD card/FTP target configured. Insert the card, click **Refresh**, or choose FTP mode. |
| `ERROR: Switch IP address (FTP) missing` | Enter the Switch IP in the GUI or pass `--ftp-host`. |
| `ERROR: USB/MTP is not available on Windows` | Use SD card or FTP on Windows; USB/MTP is Linux only. |
| `NUP extraction failed` | Python needs zstd support (`3.14+` or `backports.zstd` in WSL). The bundled Python 3.14 includes it. |
| `This dump is not update 131072` | Wrong dump/update version. Extract update `131072` (matching `games/oot-test/profile.ini`). |
| `Bundled profile not found` | Embedded repository is missing/corrupt; re-extract the package. |
| GUI does not open (`Tkinter unavailable`) | Use CLI `--cli` or check bundled Python/tkinter. |
| `CUDA`/`astcenc` download failed | Install `astcenc` in `~/.local/bin` or let OOTR2NX retry; ASTC textures need it for the RomFS diet. |
| Windows paths with spaces | The GUI/CLI handles them as list arguments; for WSL commands quote paths manually. |

### Generated files and safety

- `.env` and `games/oot-test/local.ini` are generated inside
  `payload\OOTR2NX-main` on the first run; they contain local paths but no
  keys content.
- **Never share**: `prod.keys`, `.nup`/dump, `output\titles\*.nsp`,
  `output\packs\shaders.pack`, `movies.pack`, `romfs.o2n-image`, logs.
- `Clean/replace incompatible legacy Ounce2NX files` on the push step only
  removes known legacy paths (`games/ocarina`, old NSPs, `memory-pack.bin`,
  `oot-test` romfs contents) and keeps saves. Disable it with `--no-clean`
  or the GUI checkbox if you want a non-destructive copy.

## Console / Switch issues

| Symptom | Cause / action |
|---|---|
| NSP install stuck on "checking" | Atmosphère **signature patches** missing or outdated. |
| Game does not start / crashes immediately | Check SD layout: `romfs\` exists and is **empty**, `romfs.o2n-image\0..4` present, `exefs\main` is the prepared 81,022,676-byte NSO, `exefs\main.npdm`, `rtld`, `sdk`, `subsdk0` present, `shaders.pack` present. |
| Black screen | Shader pack missing/corrupt (`shaders.pack`, `shaders.gsfold`, `shaders.uam.json`), or wrong profile/pack version. |
| Game asks for missing shaders / effects missing | `shaders.fix.pack` is absent. Fetch `logs/shader-dumps` and `logs/shaders-missing.txt` from the console and build the fix pack with the shader tools. |
| Missing foliage/grass/plants/shadows | The OOT profile deliberately skips selected shaders for speed (`gpu_skip`, `gpu_skip_shadow`). Remove those lines from `profile.ini` to restore them. |
| Out of memory / crash during loading | Ensure `romfs.o2n-image` is used (not `romfs.o2n-pack`), keep `texture_size = 256`, avoid mixing profiles from `games/ocarina`; check new budget/lines in `last.log`. |
| Slower / pop-in after audit changes | `memory_game_budget_mib = 1792` may drop/reload old scenes earlier. Test `1808` or `1824`, or revert to `1856` if needed. |
| Frame rate slow on battery | Known limitation of the fork. Use dock/charger, clocks, or lower `render` in settings. |
| Wrong HOME icon/name cached | Clear the HOME menu icon cache with the settings app (or reinstall after cache clear). |
| Old NSP with `(Teste)` still appears | Delete `Zelda Ocarina of Time (Teste).nsp` from `/switch/ounce2nx/install/` and install `Zelda Ocarina of Time.nsp` (same title ID). |
| Multiple installed versions mixed | Do not mix old `games/ocarina` with `oot-test`; keep only one profile folder per title. |

### Crash and stall diagnosis

- Check `/atmosphere/crash_reports` on the SD card for fatal reports.
- The runtime writes `/switch/ounce2nx/games/oot-test/logs/last.log` and
  `last-summary.txt`; a stall report is emitted when the game stops presenting.
- If there is no log at all, suspect process death before logging or a
  crash report in Atmosphère.
- Use `scripts/runlines.py <log>` and `scripts/pacing.py <log>` for compact
  summaries.

## Log lines to watch after audit/profile changes

| Log pattern | Meaning |
|---|---|
| `GPU arena: SetHeapSize(...) failed` | GPU arena could not grow; repeated lines indicate memory pressure. Audit fix should prevent the mesh-ring storm. |
| `deko3d allocation of 0x2800000 bytes failed` | The 40 MiB mesh ring failed to allocate. |
| `the mesh draw ring (40 MiB) failed` | Ring unavailable; draws are skipped until retry. |
| `queue 1: mesh draw ring, 40 MiB` | Ring created successfully. |
| `mesh draw ... skipped` | Mesh draws skipped (ring unavailable or room). |
| `GPU map of new memory waited` | Lazy GPU map had to wait for reclaim; identify with `gpu_map_quick = on`. |
| `game memory: budget 1792 MiB` | Active memory budget line in the status summary. |
| `game threads waited N times for memory` / `ended early` | Failed-map waits; early wake requires `memory_wait_wake = on` (not enabled in OOT profile). |
| `shader prefetch ... left out for the runtime heap's room` | Prefetch skipped reads; eviction fix should reduce this. |
| `frame ... took ... ms` | Per-frame long-frame report lines (timed frames). |
| `least free 0 MiB` | Process hit zero free memory; critical metric. |

## Getting logs back to PC

- Card reader: copy `switch/ounce2nx/games/oot-test/logs/last.log` and
  `last-summary.txt`.
- FTP:

```powershell
$env:O2N_FTP_HOST = '192.168.x.x'
$env:O2N_FTP_PORT = '5000'
& $py -I '<repo>\scripts\sdftp.py' pull-logs --game oot-test
```

- Logs can contain game/title metadata; do not post them publicly without
  reviewing.

## Recovery / rollback

- Restore an earlier profile from `output/reglages-avant-audit-20261219/`
  if present in your package, or revert in `games/oot-test/profile.ini`:
  - `memory_game_budget_mib = 1856`;
  - comment out `gpu_map_quick = on`.
- Rebuild `game.ini` (`sdftp.py write-ini`) and copy it to the SD card.
- Runtime code rollback requires restoring the previous `nvn_dk.c` /
  `nvn_priv.h` and rebuilding; previous build IDs are listed in
  `private/runtime-builds.txt`.
