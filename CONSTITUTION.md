# CONSTITUTION.md — hummbl-mesh

**Status:** v0.1
**Steward:** HUMMBL Research Institute
**Approving human:** Reuben Bowlby
**Standard:** HUMMBL Repo Standard v0.1
**Source of record:** git

## 1. Identity

`hummbl-io/hummbl-mesh` — Multi-machine agent coordination for distributed AI fleets. Swarm dispatch, file transfer, config drift detection, and fleet health monitoring. Currently a skeleton repository with proven patterns in founder-mode awaiting formalization into packaged Python modules.

- **Class:** library / framework
- **Visibility:** public
- **License:** MIT OR Apache-2.0 (dual-licensed)
- **Validation:** `python -m pytest tests/ -v` (once source modules are implemented)

## 2. Scope

This constitution operates under the HUMMBL Repo Standard and the operating-environment constitution on the host machine. This constitution may be stricter than both, never weaker.

## 3. Protected invariants

These invariants are constitutionally protected. They cannot be changed, weakened, or conditionally suspended without a constitutional amendment (§7), a KRINEIA receipt, and human approval.

1. **Zero third-party runtime dependencies.** The runtime dependency set is empty. All modules use Python stdlib only. Test dependencies (pytest, pytest-cov) in `[test]` extras only. Adding a third-party runtime dependency is a constitutional violation.
2. **Python 3.11+ floor.** All code targets Python 3.11 or later. Lowering the floor requires a constitutional amendment.
3. **Stdlib-only SSH and transfer.** Swarm dispatch, file transfer, and remote execution use Python stdlib (`subprocess`, `pathlib`, `hashlib`) and system SSH/SCP/rsync binaries. No third-party SSH libraries.
4. **Idempotent drift detection.** Config drift detection is read-only and idempotent. Running drift detection never modifies target machine state.
5. **Transfer verification.** File transfers verify integrity (checksum comparison) before reporting success. Unverified transfers are failures.
6. **Dual-license preservation.** The license is MIT OR Apache-2.0, unchanged. No proprietary license may be introduced.
7. **Mesh topology transparency.** The mesh topology and machine inventory are documented truthfully. Aspirational or planned nodes are clearly marked as future.
8. **Receipt integrity.** The Krineia chain (`_receipts/krineia/primary.jsonl`) is append-only and SHA-256-chained. No operator may rewrite history except via the documented `cut` operator.

## 4. Normative files

The following files are normative. Edits require steward review (see `CODEOWNERS`):

- `CONSTITUTION.md`
- `KRINEIA.md`
- `AGENTS.md`
- `README.md`
- `SECURITY.md`

## 5. Authority

- **Steward:** HUMMBL Research Institute
- **Approving human:** Reuben Bowlby
- **Codeowners:** `CODEOWNERS` (to be added)
- **Agent operating contract:** `AGENTS.md`
- **Receipt manifest:** `KRINEIA.md`

## 6. Receipt-triggering changes

The following changes require a KRINEIA receipt before admission:

- Any edit to `CONSTITUTION.md`, `KRINEIA.md`, or `CODEOWNERS`
- Any change to a protected invariant (Section 3)
- Any change to the mesh topology or machine inventory contract
- Any change to the transfer verification protocol
- Any change to coverage floor or CI enforcement
- Any release or version bump
- Any change to `pyproject.toml` that alters the dependency contract

## 7. Amendment

Changes to this constitution require: a PR, a KRINEIA receipt, and human approval (Reuben Bowlby). Breaking changes bump this constitution's version (SemVer) and trigger a fleet re-audit of all repos consuming this repo's outputs.
