# Contributing

Thanks for improving **OOTR2NX** / the Ounce2NX Zelda fork.

## Ground rules

- Only use and test with dumps, keys and consoles you own. Do not ask for,
  post or share keys, `.nup` files, dumps, NSPs, shader/movie packs, RomFS
  images or game logs.
- Never commit generated, machine-specific or private files:
  - `.env`, `private/`, `external/`, `build/`, `app/build/`;
  - `games/*/local.ini`, `copied.json`, profile icons/game artwork;
  - `*.nsp`, `*.nro`, `*.nso`, `*.npdm`, `*.nup`, `*.keys`, `*.log`, dumps;
  - `portable/payload/`, `portable/assets/icon.jpg`, `portable/__pycache__/`.
  The repository `.gitignore` and `scripts/check-public-tree.sh` enforce this.
- Keep the software, source comments/logs and documentation in English.
- Keep code style consistent with surrounding files (C11 for runtime,
  C++17 for UI, Python 3.10+/3.14-compatible for tools). Use the existing
  comment-heavy style for non-obvious runtime internals and invariants.

## Before opening a pull request

1. Run the public-tree check:

   ```bash
   bash scripts/check-public-tree.sh
   ```

2. Check Python syntax for touched tools/app code (for example with
   `python3 -I -c "import ast, pathlib; ast.parse(...)"`) and remove any
   generated `__pycache__`.
3. Host tests (if `cc` and Python are available):

   ```bash
   python3 -I -m unittest discover -s tests -p "test_*.py" -v
   ```

4. Update documentation when behavior, profile keys, paths, build steps or
   user-visible output change:
   - `docs/README.md` is the index;
   - reference docs live in `docs/`, source maps in directory `README.md`s,
     portable app docs in `portable/README.md` and `portable/DEVELOPER.md`;
   - add an entry to `CHANGELOG.md` for notable changes.
5. Do not claim console/performance results that were not measured on a
   console; label untested hypotheses clearly (see `docs/audit-2026-12-19.md`).

## Reporting bugs / requesting features

Use GitHub Issues and include:

- commit/build ID and whether you run the portable package or a source build;
- exact steps, expected vs actual behavior, and sanitized log excerpts
  (remove keys, dumps, title/account data and personal paths first);
- relevant profile settings (`game.ini`/`profile.ini`) but never keys/dumps.

## Security / leaked data

Do not open a public issue for exposed keys or private data; follow
[SECURITY.md](SECURITY.md).
