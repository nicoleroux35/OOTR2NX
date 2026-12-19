# Desktop app (source map)

`src/gui/` is the upstream Linux/SDL2 desktop app (borealis C++17), built to
`build/gui/ounce2nx-gui` by `scripts/build-gui.sh`. It is separate from the
**OOTR2NX** portable app (`OOTR2NX/o2n_auto.py`), which is the supported
front-end for the portable package.

The desktop app is a thin UI over `tools/engine/o2n_engine.py`: it runs engine
commands, shows their progress and log lines, and lets the user inspect/setup
a checkout.

| File | Responsibility |
|---|---|
| `main.cpp` | App entry point: borealis initialization, style, root view. |
| `app.cpp` | Window layout: sidebar pages (Games, Setup, Console, Activity, Settings) and active page. |
| `desk.cpp`, `desk.hpp` | Look-and-feel/desktop behavior on top of borealis; cards, rows, buttons, dialogs, layout helpers. |
| `engine.cpp`, `engine.hpp` | Client side of `tools/engine/o2n_engine.py`: configuration, commands, JSON/lines parsing, log buffer. |
| `games_tab.cpp` | Game list from profiles; per-game workflow steps (dump, title, shader pack, movie pack, copy, remove). |
| `console_tab.cpp` | Console connection (FTP/USB/card folder), connection test, log access, settings app upload. |
| `setup_tab.cpp` | Checkout/tools setup and environment doctor results. |
| `settings_tab.cpp` | Shader build settings (threads, memory, best-of-two, rebuild output). |
| `log_tab.cpp` | Activity log view with redaction/cleaning of addresses/serials/title IDs. |
| `tasks.cpp`, `tasks.hpp` | Task registry and polling of engine commands, progress and answers. |
| `widgets.cpp`, `widgets.hpp` | Text formatting helpers for progress, sizes and status labels. |
| `json.cpp`, `json.hpp` | Small ordered JSON reader for engine output. |
| `paths.cpp`, `paths.hpp` | Normalization of user-entered paths (same rules as `scripts/o2n_profile.py`). |
| `pick.cpp`, `pick.hpp` | Native file/folder picker wrappers (portable-file-dialogs). |
| `proc.cpp`, `proc.hpp` | Child process execution with merged stdout/stderr, cancellation (process groups/job objects). |
| `icon.cpp`, `icon.hpp` | HOME icon validation and conversion (mirrors `pack-game.py icon_problem`). |
| `screens.hpp` | Declarations for tab constructors and shared screen state. |
| `CMakeLists.txt` | Desktop/switch CMake build definitions. |
| `../borealis_notify/` | MIT notification manager replacing borealis's GPL-3.0 one. |

See `docs/gui.md` for user-facing behavior and `docs/building.md` for build
requirements.
