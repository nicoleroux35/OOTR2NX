# Security policy

## Reporting a vulnerability

Please report security issues privately through GitHub's **Report a
vulnerability** / Security Advisory feature for this repository rather than
opening a public issue. Include affected version/commit, platform, impact and
a minimal reproduction. Do not attach game dumps, keys, NSPs, packs, ROM
images or logs containing personal/account data.

## Sensitive data rules

This project never needs and must never contain:

- Nintendo keys (`prod.keys`, `title.keys`, `*.keys`), tickets or certificates;
- game dumps (`.nup`, `exefs`, `romfs`, ROM images, updates, NCA/NSP/XCI);
- generated title files (`.nsp`, `.nro`, `.nso`, `.npdm`), shader packs,
  movie packs, RomFS images, `memory-pack.bin` or game logs;
- personal configuration/local paths (`.env`, `local.ini`, `copied.json`),
  game profile artwork/icons or save files.

The `.gitignore` blocks the common paths and `scripts/check-public-tree.sh`
rejects tracked game files, keys, art and private/local paths before pushing.

## Distribution boundaries

- Source code in this repository is MIT-licensed (see `LICENSE`) with
  third-party components under their own licences (`docs/licences.md`).
- Release bundles are built by users from their own owned copies and contain
  third-party binaries under compatible licences; never upload a bundle that
  includes game-derived content or keys.
- The portable app writes `.env` and `local.ini` inside its embedded repository
  with local paths only (no key material). Treat them as private local files.

## Supported versions

Security fixes are applied to the current `main` branch. There is no long-term
support branch for older experimental snapshots.
