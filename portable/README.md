# OOTR2NX

**Ready-to-use** assistant (Windows and Linux) to install and run *Zelda: Ocarina of Time* (Switch 2, update 131072) on a Switch 1 with the Ounce2NX fork (profile `oot-test`, EVT204 + audit fixes).

> **Source repository note:** this directory is the portable launcher source
> (`portable/` in the repository). In a ready-to-use release it is copied to
> `OOTR2NX/` together with `payload/` (bundled Python, tools, prebuilt runtime
> and an embedded copy of this repository). The app expects that payload at
> runtime; see [`DEVELOPER.md`](DEVELOPER.md). Runtime payloads, generated
> NSPs/packs, local profile icons and local `.env`/`local.ini` are never committed. The portable app icon `assets/icon.jpg` is part of the source tree.

You only provide:
1. your **`.nup`** file (your own dump);
2. your **`prod.keys`** file (your own keys);
3. an **SD card** in a reader (or the Switch's **FTP** address, or USB/MTP on Linux).

The application takes care of everything else. Developer documentation for this app is in [`DEVELOPER.md`](DEVELOPER.md).

## What is included (no installation)

On **Windows**, everything is bundled in `payload/` — nothing to install (no Python, no WSL, no ffmpeg, no devkitPro):

- bundled Python 3.14 with tkinter, numpy, lz4 and zstd (`payload/python-win/`);
- prebuilt Ounce2NX runtime (`payload/runtime/o2n-game.nso`, `o2n-game.npdm`, build `7ba822e8023de567`);
- patched Windows uam + self-contained Windows shader translator (`payload/bin/win/o2n-uam-win.exe`, `payload/xlate-win/`);
- NSP tools (`hacbrewpack.exe`, `nacptool.exe`, `npdmtool.exe`);
- RomFS tools: `libzstd.dll`, `zbic.dll`, `texconv.exe` (BC6H/BC7 decoding), `astcenc.exe`, `o2n_romfs_image.exe`;
- `ffmpeg.exe` + `ffprobe.exe` for the movie pack;
- HOME menu icon (`assets/icon.jpg`, 256x256 baseline JPEG) embedded in the NSP.

On **Linux**, the package also provides the Linux binaries (`payload/bin/linux/{hacbrewpack,nacptool,npdmtool,astcenc}`, `payload/bin/o2n-uam-linux`, `payload/xlate-linux/`, prebuilt runtime). The pipeline runs natively; you only need a system Python 3.10+ with tkinter, numpy and lz4 (or let pip install them), `libzstd` and Mesa EGL (standard system libraries), and `ffmpeg` if `movies.pack` has to be rebuilt.

## Launch

### Windows
Double-click **`OOTR2NX.bat`** (it uses the bundled Python `payload\python-win\python.exe` first).

### Linux
```bash
bash OOTR2NX.sh
# or: python3 o2n_auto.py
```

### Command line
```bash
python o2n_auto.py --cli --nup "/path/game.nup" --keys "/path/prod.keys" --sd "D:\\" --clean
# Linux:
python3 o2n_auto.py --cli --nup /path/game.nup --keys /path/prod.keys \
  --out /path/output --dump /path/dump \
  --mode sd --sd /media/user/SWITCHSD --clean
# Switch over FTP:
python3 o2n_auto.py --cli ... --mode ftp --ftp-host 192.168.1.50 --ftp-port 5000
```
Options: `--check-env`, `--save-config`, `--mode sd|ftp|usb`, `--ftp-host/--ftp-port/--ftp-user/--ftp-pass`, `--no-clean`, `--ffmpeg FOLDER`, `--jobs 6 --mem-gib 6`.

## What the application does

1. extracts the `.nup` (`updates/131072/exefs` + `romfs`);
2. checks the dump `module_id` values against the profile;
3. writes `games/oot-test/local.ini` (with `icon = assets/icon.jpg`) and `.env`;
4. builds the Ounce2NX runtime + NSP title (`pack-game.py` + `prod.keys`, icon included);
5. extracts shaders, then translates/compiles/packages them (`shaders.pack`, `shaders.gsfold`, `shaders.uam.json`) — automatic resume;
6. re-encodes movies (`movies.pack`);
7. builds the trimmed RomFS image (`romfs.o2n-image/0..4`): textures, models, heap, RSTB, image, check;
8. generates `game.ini`;
9. prepares the ZBIC `main` (standard Switch 1 NSO);
10. copies and SHA-256 verifies files on the SD card / Switch (FTP or USB), with optional cleanup of incompatible legacy Ounce2NX files (`games/ocarina`, old NSPs, `memory-pack.bin`, contents of the `oot-test` `romfs` folder). Saves and the rest of the card are not touched.

Every completed step is skipped automatically. You can restart the application at any time: shaders and RomFS resume where they stopped.

## Graphical interface

- **.nup file**, **prod.keys**, **Output folder**, **Extracted dump folder**: auto-detected if the standard layout is present, otherwise use the **Browse** buttons. The OOTR2NX-main repository is bundled in `payload\OOTR2NX-main` and needs no path.
- **Destination**:
  - **SD card**: detected removable drives (**Refresh** button) or a root folder;
  - **Switch over FTP (Wi-Fi)**: IP, port (5000), username/password (DBI or another console FTP server);
  - **Switch over USB/MTP**: Linux only (`gio` + `gvfs-mtp`).
- **Clean/replace incompatible legacy Ounce2NX files**: checked by default.
- **Run all**: runs the whole pipeline. **Stop** stops it cleanly.
- **Check environment**: status of files, payload, NUP, keys, card.
- Settings are saved in `%APPDATA%\OOTR2NX\config.json` (Windows) or `~/.config/ootr2nx/config.json` (Linux).

## Folder layout created on the SD card / Switch

```text
/switch/ounce2nx/install/Zelda Ocarina of Time.nsp
/switch/ounce2nx/games/oot-test/game.ini
/switch/ounce2nx/games/oot-test/shaders.pack (+ .gsfold, .uam.json, .fix.pack if present)
/switch/ounce2nx/games/oot-test/movies.pack
/switch/ounce2nx/games/oot-test/updates/131072/exefs/{main prepared, main.npdm, rtld, sdk, subsdk0}
/switch/ounce2nx/games/oot-test/updates/131072/romfs/            (must be an EMPTY folder)
/switch/ounce2nx/games/oot-test/updates/131072/romfs.o2n-image/0..4
/switch/ounce2nx/Ounce2NX.nro                                     (if the settings app is provided/built)
```

## Typical durations (4 cores / 8 threads)

- NUP extraction: a few minutes.
- Runtime + NSP: ~1 min.
- Shaders: ~3 h (translation ~15 min, compilation ~2 h 30, mesh + pack ~10 min), resume per shader.
- Movies: ~30–45 min if they have to be rebuilt (26 movies).
- RomFS: ~2 h 35 (textures ~1 h 45, models ~35 min, image ~30 min).
- SD card copy: ~15 min for ~18.7 GiB at ~20 MB/s (resume/hash verification).

## Troubleshooting

| Problem | Solution |
|---|---|
| NSP stuck on "checking" on the Switch | Missing Atmosphère signature patches. |
| Game does not start | Check that `romfs` is an empty folder, `romfs.o2n-image/0..4` are present, `exefs/main` is 81,022,676 bytes, `shaders.pack` is present. Fetch the logs (`payload\OOTR2NX-main\scripts\sdftp.py pull-logs --game oot-test`). |
| `shaders.fix.pack` missing | Normal on first launch: it is built from the shaders dumped by the console (`logs/shader-dumps`, `logs/shaders-missing.txt`). |
| Old version on the card | Leave **Clean/replace** checked, or remove `games/ocarina`, old NSPs and `memory-pack.bin`. |
| `astcenc`/`texconv`/etc. missing | The payload must be complete (`payload/bin/win`, `payload/xlate-win`, `payload/python-win`). Use **Check environment**. |

## Sharing

- This software, its scripts and the fork's tools may be shared (respect the repository licenses).
- **Never share**: `prod.keys`, `.nup` dump or extracted dump folder, NSP, `shaders.pack`, `movies.pack`, `romfs.o2n-image`, game logs. Each user must provide their own `.nup` and `prod.keys`.

## More documentation

- `DEVELOPER.md` — application internals, pipeline steps, extension guide.
- `payload\OOTR2NX-main\docs\README.md` — documentation index for the embedded repository (architecture, engine switches, profile, testing, audit, troubleshooting, glossary).
