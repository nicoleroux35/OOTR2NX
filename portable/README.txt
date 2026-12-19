OOTR2NX - READY-TO-USE PORTABLE PACKAGE (Windows / Linux)
==========================================================

You only provide: your .nup file, your prod.keys, and an SD card
(or your Switch's FTP address / USB on Linux).
EVERYTHING ELSE IS BUNDLED: Python, tools, runtime, ffmpeg, astcenc,
texconv, libzstd, zbic, uam, xlate, HOME menu icon, etc.

Windows: NO installation required.
1. Extract this folder (or the zip archive) wherever you want.
2. Double-click: OOTR2NX\OOTR2NX.bat
3. Choose the .nup, prod.keys, the detected SD card (or FTP IP).
4. Click "Run all".

Linux:
- bash OOTR2NX/OOTR2NX.sh
  (requires python3 + tkinter, numpy, lz4; system libzstd and Mesa EGL;
   ffmpeg if movies.pack needs to be rebuilt. The game binaries are provided
   in OOTR2NX/payload/bin/linux and payload/xlate-linux.)

Contents:
- OOTR2NX\             the application (graphical interface + command line)
  payload\OOTR2NX-main\  bundled Ounce2NX fork repository (oot-test profile, EVT204 + audit fixes)
- COMPLETE-GUIDE.md    complete step-by-step guide
- COMPLETE-TUTORIAL.md detailed tutorial

The application does everything automatically:
- .nup extraction (update 131072) and dump verification;
- runtime/NSP build with the Zelda icon in the HOME menu;
- shader pack (translation + compilation, automatic resume);
- movie pack (VP9 re-encode 1280x720 30 fps);
- trimmed RomFS image (textures, models, heap, RSTB, ~17.5 GiB image);
- game.ini, ZBIC main preparation, copy + verification to the SD card
  or the Switch (SD card, Wi-Fi FTP, USB/MTP on Linux);
- cleanup of incompatible legacy Ounce2NX files (games/ocarina,
  old NSPs, memory-pack.bin) without touching save data.

Already completed steps are skipped automatically. You can restart at any time:
it resumes where it stopped (a full first run takes several hours, especially
shaders ~3 h and RomFS ~2 h 35).

IMPORTANT: never share your generated files (NSP, shaders.pack,
movies.pack, romfs.o2n-image, logs) or your keys/dump: they contain game data.
Each user must provide their own .nup and their own prod.keys.

Documentation:
- README.txt / COMPLETE-GUIDE.md / COMPLETE-TUTORIAL.md  user guides (this folder)
- OOTR2NX\README.md                                      application user guide
- OOTR2NX\DEVELOPER.md                                   application developer guide
- OOTR2NX\payload\OOTR2NX-main\docs\README.md            documentation index
- OOTR2NX\payload\OOTR2NX-main\docs\architecture.md      architecture
- OOTR2NX\payload\OOTR2NX-main\docs\testing.md           testing and validation
- OOTR2NX\payload\OOTR2NX-main\docs\audit-2026-12-19.md  latest performance/memory audit
- OOTR2NX\payload\OOTR2NX-main\docs\troubleshooting.md   troubleshooting
- OOTR2NX\payload\OOTR2NX-main\docs\glossary.md          glossary
