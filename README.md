# hummbl-mesh

Multi-machine agent coordination for distributed AI fleets. Swarm dispatch, file transfer, config drift detection, and fleet health monitoring.

## What This Is

A framework for coordinating AI agents across multiple machines (laptops, desktops, servers, edge devices). Currently operational across a 3-machine mesh (MacBook Pro, Windows desktop, Mac Mini server) with plans for edge expansion.

**Extraction status: NEEDS FORMALIZATION** -- Currently ad-hoc scripts and skills in the archived founder-mode repository (scavenge-only). The patterns are proven but not packaged.

## Capabilities

- **Swarm dispatch**: Fan-out/fan-in orchestration across machines via SSH
- **File transfer**: SCP/rsync with verification between mesh nodes
- **Config drift detection**: Compare tool versions, settings, and state across machines
- **Fleet health**: Unified health checks across all machines (disk, CPU, services, sync)
- **Machine inventory**: Hardware and software inventory with diff capability
- **Skill sync**: Push skills, hooks, and config to all mesh nodes

## Mesh Topology

```
MBP (MacBook Pro M2)          -- Development, orchestration
  ├── Windows Desktop (RTX 3080 Ti) -- GPU inference, training, games
  └── nodezero (Mac Mini M4 Pro)    -- Primary inference, CI, services
      └── [future] Jetson Nano      -- Edge watchdog
```

## Structure

```
docs/
  architecture.md      # Mesh topology and communication patterns
  machine-profiles.md  # Per-machine capabilities and constraints
  sync-protocol.md     # What gets synced, how, and when
src/
  dispatch.py          # Swarm task dispatch via SSH
  transfer.py          # File transfer with verification
  drift.py             # Config drift detection
  health.py            # Fleet health aggregation
  inventory.py         # Machine inventory and diff
tests/
examples/
```

## License

MIT. See [LICENSE](LICENSE).
