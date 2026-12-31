# hummbl-mesh Roadmap

This document outlines the strategic direction and technical evolution of
**hummbl-mesh**, the multi-machine agent coordination framework for distributed
AI fleets.

---

## Current Status: v0.1 (Skeleton / Formalization)

**Focus:** Extracting proven founder-mode patterns into packaged, tested Python
modules. The 3-machine mesh (MBP, Windows desktop, nodezero) is operational with
ad-hoc scripts; the goal is to formalize those scripts into the `src/` modules
listed in the README.

- ✅ Repository scaffold (directories, .gitkeep, .gitignore)
- ✅ README with honest extraction-status marker
- ✅ AGENTS.md agent guidance
- ✅ CLAUDE.md for AI assistants
- ✅ SECURITY.md vulnerability reporting
- ✅ CI: docs lifecycle validation (`.github/workflows/ci.yml`)
- ✅ CI: Gitea workflow for bidirectional CI (`.gitea/workflows/ci.yml`)
- ✅ Dual license (MIT OR Apache-2.0)
- ✅ Fleet audit (2026-08-23) documenting skeleton state
- ⬜ `pyproject.toml` with package metadata and `[test]` extras
- ⬜ Source modules (M1-M6) — all planned, none implemented
- ⬜ Test suite — empty (`tests/.gitkeep` only)
- ⬜ Documentation (`docs/architecture.md`, `docs/machine-profiles.md`,
  `docs/sync-protocol.md`)

---

## Phase 1: Core Module Extraction (v0.1 → v0.2)

**Focus:** Extract the 5 primary modules from founder-mode scripts into `src/`
with tests.

### v0.2.0: Swarm Dispatch + File Transfer

- **M1 `src/dispatch.py`** — SSH-based fan-out/fan-in task dispatch
- **M2 `src/transfer.py`** — SCP/rsync file transfer with checksum verification
- **`pyproject.toml`** — package metadata, `[test]` extras, zero runtime deps
- **Tests** for dispatch and transfer (normal, failure, edge cases)
- **`docs/architecture.md`** — mesh topology and communication patterns

### v0.3.0: Drift Detection + Fleet Health

- **M3 `src/drift.py`** — config drift detection (read-only, idempotent)
- **M4 `src/health.py`** — fleet health aggregation (disk, CPU, services, sync)
- **Tests** for drift and health modules
- **`docs/machine-profiles.md`** — per-machine capabilities and constraints

---

## Phase 2: Inventory and Sync (v0.4 → v0.5)

**Focus:** Complete the module set and add sync protocol documentation.

### v0.4.0: Machine Inventory

- **M5 `src/inventory.py`** — hardware/software inventory with diff capability
- **Tests** for inventory module
- **`docs/sync-protocol.md`** — what gets synced, how, and when

### v0.5.0: Skill Sync

- **M6 skill sync** — push skills, hooks, and config to all mesh nodes
- **Tests** for skill sync (including rollback scenarios)
- **Coverage threshold** — establish 80% coverage floor in `pyproject.toml`

---

## Phase 3: Edge Expansion (v0.6+)

**Focus:** Extend the mesh beyond the 3-machine core to edge devices.

- **Jetson Nano integration** — edge watchdog node profile and health checks
- **Dynamic node join/leave** — handling intermittent edge nodes
- **Partial-mesh dispatch** — dispatch to node subsets based on capability
  profiles
- **SSH connection pooling** — avoid connection exhaustion as mesh grows

---

## Phase 4: Production Maturity (v1.0+)

**Focus:** Hardening and formal verification.

- **Formal verification** — model checking of dispatch fan-out concurrency
- **Performance benchmarking** — stress-testing dispatch and transfer under
  high node counts
- **Python 3.14 CI** — add 3.14 to CI matrix once stable
- **API stability guarantee** — SemVer commitment for all public module
  interfaces

---

_Copyright 2026 Reuben Bowlby. All rights reserved._
