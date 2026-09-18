# Changelog

All notable changes to **hummbl-mesh** are documented here.

Format follows [Keep a Changelog](https://keepachangelog.com/en/1.0.0/).
Versions follow [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

---

## [Unreleased]

### Added

- **Governance doc stack** — brought the repository to the full 17-doc HUMMBL
  standard: CONSTITUTION.md, KRINEIA.md, DOCTRINE.md, CONTRIBUTING.md,
  CODE_OF_CONDUCT.md, TRADEMARK.md, COMMERCIAL_USE.md, PRIMITIVES.md, ROADMAP.md,
  AUDIT.md, BRAND_GUIDELINES.md, SCAVENGE.md, CHANGELOG.md (AGENTS.md, CLAUDE.md,
  README.md, SECURITY.md already existed).
- **CONSTITUTION.md** — protected invariants specific to mesh coordination:
  zero runtime deps, Python 3.11+ floor, stdlib-only SSH/transfer, idempotent
  drift detection, transfer verification, dual-license preservation, mesh
  topology transparency, receipt integrity.
- **KRINEIA.md** — repo-local KRINEIA manifest for `hummbl-io/hummbl-mesh`
  with primary chain `hummbl-mesh-primary`.
- **DOCTRINE.md** — thesis (multi-machine coordination as a stdlib-only
  library problem), conceptual vocabulary, design principles, boundaries, and
  open questions.
- **PRIMITIVES.md** — canonical reference for 6 planned modules (M1-M6):
  dispatch, transfer, drift, health, inventory, skill sync.
- **ROADMAP.md** — four-phase development plan from skeleton extraction
  through edge expansion and production maturity.
- **AUDIT.md** — current audit documenting skeleton state, dual CI workflows,
  missing pyproject.toml, and README license discrepancy.
- **SCAVENGE.md** — active-repo declaration (not a scavenging target).

---

## [0.1.0] — 2026-08-26

### Added

- Initial repository scaffold with `docs/`, `src/`, `tests/`, `examples/`
  directories (`.gitkeep`).
- `README.md` describing multi-machine agent coordination: swarm dispatch,
  file transfer, config drift detection, fleet health monitoring, machine
  inventory, and skill sync. Mesh topology documented (MBP, Windows desktop,
  nodezero, future Jetson Nano). Extraction status honestly marked as
  NEEDS FORMALIZATION.
- `AGENTS.md` — agent guidance for mesh coordination scope, session rules,
  branching conventions, and multi-agent coordination via the bus.
- `CLAUDE.md` — Claude Code project file with conventions.
- `SECURITY.md` — vulnerability reporting policy via GitHub Security
  Advisories.
- `LICENSE` — dual-licensed as MIT OR Apache-2.0 (with `LICENSE-MIT` and
  `LICENSE-APACHE` full texts).
- `.gitignore` — fleet template covering OS files, Python, Node, Rust,
  secrets, HUMMBL fleet state, and IDE files.
- `.github/workflows/ci.yml` — GitHub Actions docs lifecycle validation
  (SHA-pinned checkout, self-hosted runner, PowerShell).
- `.gitea/workflows/ci.yml` — Gitea CI for bidirectional CI (Python 3.11,
  ruff, mypy, pytest — all continue-on-error).
- `docs/audits/AUDIT-2026-08-23.md` — fleet audit documenting skeleton state and
  README drift (references 8 files that don't exist yet).
