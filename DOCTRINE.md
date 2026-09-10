# DOCTRINE.md — hummbl-mesh

**Status:** v0.1
**Steward:** HUMMBL Research Institute

## 1. Thesis

hummbl-mesh is the multi-machine coordination layer for distributed AI fleets.
The core bet is that swarm dispatch, file transfer, config drift detection, and
fleet health monitoring are a stdlib-only library problem: the coordination
primitives should use Python's standard library and system SSH/SCP/rsync
binaries, with no third-party runtime dependencies, so the framework is
auditable line-by-line and embeddable on any machine in the mesh — from a
MacBook Pro to a Jetson Nano edge node.

The patterns are proven: a 3-machine mesh (MacBook Pro M2, Windows desktop with
RTX 3080 Ti, Mac Mini M4 Pro server) has been operating in founder-mode with
ad-hoc scripts and skills. hummbl-mesh is the formalization of those proven
patterns into packaged, tested, reusable Python modules. The extraction status
is honestly marked as NEEDS FORMALIZATION — the repo is a skeleton, not a
finished product.

The mesh is the substrate: swarm dispatch fans tasks out across machines via
SSH, file transfer moves artifacts with checksum verification, drift detection
keeps tool versions and settings consistent, and fleet health gives a unified
view of disk, CPU, services, and sync state across all nodes.

## 2. Conceptual vocabulary

- **Mesh** — the set of machines participating in coordination (currently 3:
  MBP, Windows desktop, nodezero).
- **Swarm dispatch** — fan-out/fan-in task orchestration across mesh nodes via
  SSH. A task is dispatched to one or more machines, executed, and results are
  collected.
- **File transfer** — SCP/rsync-based file movement between mesh nodes with
  checksum verification. A transfer is not complete until integrity is
  verified.
- **Config drift** — divergence in tool versions, settings, or state across
  mesh machines. Drift detection is read-only and idempotent.
- **Fleet health** — unified health checks across all machines: disk usage,
  CPU load, running services, and sync status.
- **Machine inventory** — hardware and software inventory per machine with
  diff capability to compare across the mesh.
- **Skill sync** — pushing skills, hooks, and configuration to all mesh nodes
  to maintain consistency.
- **Node** — a single machine in the mesh with a declared profile (hardware,
  role, constraints).

## 3. Design principles

1. **Stdlib-only, zero dependencies.** The framework runs on Python 3.11+ with
   no third-party runtime deps, using system SSH/SCP/rsync binaries for remote
   operations. This makes it auditable and deployable on any mesh node,
   including resource-constrained edge devices.
2. **Proven before packaged.** Modules are extracted from founder-mode scripts
   only after the patterns have survived real daily use across the 3-machine
   mesh.
3. **Idempotent by default.** Drift detection and health checks never modify
   target machine state. Operations that change state (skill sync, config
   push) are explicit and opt-in.
4. **Verify, don't trust.** File transfers verify integrity via checksum
   comparison. A transfer without verification is a failure, not a success.
5. **Topology-aware.** The mesh topology is documented and machine profiles
  declare capabilities and constraints. Dispatch respects what each node can
  actually run.
6. **Fail loudly, never silently.** SSH failures, transfer mismatches, and
   drift violations are reported, not swallowed. Silent failures in a
   distributed system compound into untraceable state corruption.

## 4. Boundaries

hummbl-mesh provides the coordination primitives for multi-machine fleets; it
is not an agent orchestration platform, does not decide which agent runs a
task, and does not define governance invariants (that is hummbl-governance).
It does not replace the coordination bus — it uses the bus for notifications
(swarm dispatch status, transfer updates, drift alerts, health reports). It is
Python-only; non-Python mesh nodes integrate via SSH commands, not by importing
this library. It does not manage individual agent lifecycles or reasoning; it
manages the machines those agents run on. It is not a configuration management
tool like Ansible or Salt — it detects drift and reports it, it does not
enforce desired state.

## 5. Open questions

- How should the mesh handle dynamic node join/leave (e.g., a Jetson Nano
  coming online intermittently as an edge watchdog)?
- What is the right abstraction for partial-mesh dispatch (dispatch to a
  subset of nodes based on capability profiles)?
- Should skill sync support rollback, and if so, how is the previous state
  captured?
- How should the framework handle SSH authentication across heterogeneous
  machines (key-based, agent forwarding, etc.) without storing credentials?
- What is the right boundary between fleet health monitoring and the
  governance health probe primitive?
- As the mesh grows beyond 3 machines, what concurrency model should dispatch
  use to avoid SSH connection exhaustion?
