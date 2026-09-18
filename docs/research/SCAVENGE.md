# SCAVENGE.md — hummbl-mesh

## Status

**Active repository.** This repo is not archived and not in scavenger mode.

hummbl-mesh is an active skeleton repository in the formalization phase. The
multi-machine coordination patterns (swarm dispatch, file transfer, config
drift, fleet health) are proven in founder-mode across a 3-machine mesh and
are being extracted into packaged Python modules in `src/`.

## Scavenge policy

This repo is **not** a scavenging target. It is a development target. Do not
extract code out of this repo — extract founder-mode scripts *into* this repo.

## What's here

- Governance doc stack (17-doc standard) — complete
- README with honest extraction-status marker
- CI workflows (GitHub Actions + Gitea)
- Dual license (MIT OR Apache-2.0)
- Planned modules: M1-M6 (see `docs/doctrine/PRIMITIVES.md` and `docs/architecture/ROADMAP.md`)
- Prior audit: `docs/audits/AUDIT-2026-08-23.md`

## What's not here (yet)

- Source modules (`src/dispatch.py`, `src/transfer.py`, `src/drift.py`,
  `src/health.py`, `src/inventory.py`)
- Test suite (`tests/`)
- `pyproject.toml` package metadata
- Documentation (`docs/architecture.md`, `docs/machine-profiles.md`,
  `docs/sync-protocol.md`)
