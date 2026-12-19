# Documentation index

Documentation is split by audience. All active documents are in English.

## Portable package (start here)

| Document | Audience | Contents |
|---|---|---|
| [portable/README.txt](../portable/README.txt) | user | Quick start, package layout, legal/share warning |
| [portable/COMPLETE-GUIDE.md](../portable/COMPLETE-GUIDE.md) | user | Complete install/update guide, SD layout, troubleshooting, log checks |
| [portable/COMPLETE-TUTORIAL.md](../portable/COMPLETE-TUTORIAL.md) | user | Step-by-step tutorial from `.nup` to console |
| [portable/README.md](../portable/README.md) | user | Portable application features, interface, CLI, SD layout |
| [portable/DEVELOPER.md](../portable/DEVELOPER.md) | developer | `o2n_auto.py` pipeline, config, payload/embedded repo, extending and testing |

In the source repository, the portable launcher source lives in `portable/`.
The ready-to-use release copies it to `OOTR2NX/`, embeds this repository at
`payload/OOTR2NX-main`, and adds the binary/tool payload. In the release, the
portable guides are at the package root.

## Repository reference

| Document | Contents |
|---|---|
| [architecture.md](architecture.md) | System layers, boot flow, memory/GPU/video systems, frame-ahead/sync-ahead, geometry fold, diagnostics |
| [profile.md](profile.md) | Game profiles, `profile.ini`, `local.ini`, patches, options, cave code, profile keys |
| [engine-switches.md](engine-switches.md) | Runtime/GPU/memory switches in `game.ini` and profiles |
| [building.md](building.md) | Build prerequisites, targets, Windows/MSYS2 notes, release builds |
| [usage.md](usage.md) | Command-line workflow, shader/movie/RomFS packing, SD/FTP/USB copy commands |
| [gui.md](gui.md) | Upstream desktop app and AppImage |
| [romfs.md](romfs.md) | Large-game RomFS image, texture/model diet, heap/RSTB lowering |
| [testing.md](testing.md) | Syntax/build checks, host tests, portable smoke test, console validation checklist |
| [audit-2026-12-19.md](audit-2026-12-19.md) | Performance/memory audit: measured baseline, implemented fixes, pending console validation |
| [troubleshooting.md](troubleshooting.md) | Consolidated package, console and log troubleshooting |
| [glossary.md](glossary.md) | Terms and acronyms (EVT, NVN, deko3d, lazy memory, packs, NSP/RomFS, etc.) |
| [faq.md](faq.md) | Frequently asked questions |
| [licences.md](licences.md) | Third-party licences and source availability |
| [upstream-prs.md](upstream-prs.md) | Changes suitable for upstream Ounce2NX |

## Game pages

- [games/oot-test/README.md](../games/oot-test/README.md) — Zelda: Ocarina of Time profile, settings, state.
- [games/oot-test/PROGRESS.md](../games/oot-test/PROGRESS.md) — test-by-test history including the 2026-12-19 audit section.

## Source directory READMEs

- [src/runtime/README.md](../src/runtime/README.md)
- [src/common/README.md](../src/common/README.md)
- [src/game/README.md](../src/game/README.md)
- [src/settings/README.md](../src/settings/README.md)
- [src/gui/README.md](../src/gui/README.md)
- [include/o2n/README.md](../include/o2n/README.md)
- [tools/README.md](../tools/README.md)
- [scripts/README.md](../scripts/README.md)

## Other root files

- [README.md](../README.md) - repository overview, quick start, credits, licence summary.
- [CHANGELOG.md](../CHANGELOG.md) - release and audit-build change lists.
- [CONTRIBUTING.md](../CONTRIBUTING.md) - contribution and public-tree hygiene rules.
- [SECURITY.md](../SECURITY.md) - private reporting and data-handling rules.
- [tests/README.md](../tests/README.md) - host test suite layout and commands (if present; the portable embedded copy omits tests).

## Validation status

The current packaged runtime is build `7ba822e8023de567` (EVT204 profile + audit
fixes). It compiled cleanly, the host test suite passed in the development
checkout (151 tests, 25 environment skips), and the portable pipeline was
exercised through NSP/ZBIC generation. **Console validation of the audit fixes
is pending**; see [audit-2026-12-19.md](audit-2026-12-19.md).
