# hummbl-mesh Primitives — Reference

**Version:** v0.1 (skeleton)
**Implemented modules:** 0 (all planned, none yet formalized)
**Planned modules:** 6 (M1-M6)
**Status:** NEEDS FORMALIZATION — patterns proven in founder-mode, not yet
packaged into `src/`

This document is the canonical reference for all hummbl-mesh coordination
primitives. Each module corresponds to a proven pattern from the 3-machine
mesh (MacBook Pro M2, Windows desktop RTX 3080 Ti, Mac Mini M4 Pro server)
that needs to be extracted into a tested Python module.

---

## Planned modules (M1-M6)

### Swarm Dispatch (M1)

| Field | Value |
|---|---|
| Module | `src/dispatch.py` |
| Description | Fan-out/fan-in task orchestration across mesh nodes via SSH. Dispatches a task to one or more machines, executes via `subprocess`, and collects results. |
| Invariant enforced | Topology-aware dispatch respects machine capability profiles |
| Dependencies | Python stdlib (`subprocess`, `json`, `pathlib`), system SSH binary |
| Status | Planned — pattern proven in founder-mode |

### File Transfer (M2)

| Field | Value |
|---|---|
| Module | `src/transfer.py` |
| Description | SCP/rsync-based file movement between mesh nodes with checksum verification. A transfer is not complete until integrity is verified. |
| Invariant enforced | Transfer verification — checksum mismatch is a failure, not a success |
| Dependencies | Python stdlib (`subprocess`, `hashlib`, `pathlib`), system SCP/rsync binaries |
| Status | Planned — pattern proven in founder-mode |

### Config Drift Detection (M3)

| Field | Value |
|---|---|
| Module | `src/drift.py` |
| Description | Compare tool versions, settings, and state across mesh machines. Read-only and idempotent — never modifies target machine state. |
| Invariant enforced | Idempotent drift detection — running drift detection never mutates state |
| Dependencies | Python stdlib (`subprocess`, `json`, `difflib`) |
| Status | Planned — pattern proven in founder-mode |

### Fleet Health (M4)

| Field | Value |
|---|---|
| Module | `src/health.py` |
| Description | Unified health checks across all machines: disk usage, CPU load, running services, and sync status. Aggregates results into a single fleet view. |
| Invariant enforced | Read-only health checks — no state mutation on target machines |
| Dependencies | Python stdlib (`subprocess`, `json`, `platform`) |
| Status | Planned — pattern proven in founder-mode |

### Machine Inventory (M5)

| Field | Value |
|---|---|
| Module | `src/inventory.py` |
| Description | Hardware and software inventory per machine with diff capability to compare across the mesh. Captures CPU, GPU, memory, disk, OS, and installed tool versions. |
| Invariant enforced | Inventory is a snapshot — read-only, no state mutation |
| Dependencies | Python stdlib (`subprocess`, `json`, `platform`) |
| Status | Planned — pattern proven in founder-mode |

### Skill Sync (M6)

| Field | Value |
|---|---|
| Module | (not yet assigned a file) |
| Description | Push skills, hooks, and configuration to all mesh nodes to maintain consistency. State-modifying operation — explicit and opt-in. |
| Invariant enforced | Skill sync is opt-in and explicit — never automatic |
| Dependencies | Python stdlib (`subprocess`, `pathlib`, `hashlib`), system rsync |
| Status | Planned — pattern proven in founder-mode |

---

## Module categories

| Category | Modules | Status |
|---|---|---|
| Swarm Dispatch | M1 | Planned |
| File Transfer | M2 | Planned |
| Config Drift | M3 | Planned |
| Fleet Health | M4 | Planned |
| Machine Inventory | M5 | Planned |
| Skill Sync | M6 | Planned |
| **Total** | **6** | **0 implemented** |

---

## Planned documentation

The README references three docs that need to be written:

| Doc | Path | Description | Status |
|---|---|---|---|
| Architecture | `docs/architecture.md` | Mesh topology and communication patterns | Not started |
| Machine Profiles | `docs/machine-profiles.md` | Per-machine capabilities and constraints | Not started |
| Sync Protocol | `docs/sync-protocol.md` | What gets synced, how, and when | Not started |

---

## Mesh topology

```
MBP (MacBook Pro M2)          -- Development, orchestration
  ├── Windows Desktop (RTX 3080 Ti) -- GPU inference, training, games
  └── nodezero (Mac Mini M4 Pro)    -- Primary inference, CI, services
      └── [future] Jetson Nano      -- Edge watchdog
```

| Node | Hardware | Role | Status |
|---|---|---|---|
| MBP | MacBook Pro M2 | Development, orchestration | Active |
| Windows Desktop | RTX 3080 Ti | GPU inference, training | Active |
| nodezero | Mac Mini M4 Pro | Primary inference, CI, services | Active |
| Jetson Nano | (TBD) | Edge watchdog | Future |

---

## See also

- `README.md` — repo overview and structure
- `DOCTRINE.md` — design principles and boundaries
- `docs/architecture/ROADMAP.md` — development phases
- `docs/audits/AUDIT-2026-08-23.md` — skeleton-state audit
