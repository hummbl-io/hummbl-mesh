# AGENTS.md

Agent guidance for hummbl-mesh.

## Identity & Purpose

This repo contains multi-machine agent coordination: swarm dispatch, file transfer, config drift, fleet health. Part of the HUMMBL ecosystem.

## Agent Role

Agents working in this repository are responsible for:
- Maintaining swarm dispatch systems
- Managing file transfer protocols
- Detecting and resolving config drift
- Monitoring fleet health
- Coordinating multi-machine agent operations

## Session Rules

1. **Maintain swarm dispatch**: Keep swarm dispatch systems operational
2. **Manage file transfers**: Ensure file transfer protocols work correctly
3. **Detect config drift**: Monitor and resolve config drift across machines
4. **Monitor fleet health**: Track fleet health metrics
5. **Coordinate operations**: Coordinate multi-machine agent operations

## Branching and Commit Conventions

- Branch naming: `type/agent/short-desc` (e.g., `feat/claude/swarm-dispatch-update`)
- Commit format: Conventional Commits (`feat:`, `fix:`, `refactor:`, `docs:`, `chore:`, `ci:`)
- Merge strategy: squash-merge to `main`; rebase locally before PR
- CI must be green before merge; no direct pushes to `main`

## Multi-Agent Coordination

Agents coordinate via the coordination bus for:
- Swarm dispatch notifications
- File transfer status updates
- Config drift alerts
- Fleet health reports

Post to the bus using the invoking agent's evidenced canonical identity
(bare name only, no parentheticals). Do not infer identity or permission
from a product or model. The approved sender roster lives at
`~/.agents/rules/agent-roster.md`. If your identity is not on the roster,
do not post — escalate to the operator. Follow current fleet instructions
for the canonical bus wrapper, host, surface, and lane fields. Post only
when the operator's current scope permits.

## Conventions

- **Python 3.11+ required**
- **Zero third-party runtime dependencies** (stdlib-only)
- **Commit format**: Conventional Commits
- **All claims must cite sources or be tagged UNVERIFIED**

## Off-limits

- Never modify swarm dispatch without operator approval
- Never push to `main` directly — PRs only
