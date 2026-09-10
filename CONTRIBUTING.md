# Contributing to hummbl-mesh

Thank you for considering contributing to hummbl-mesh. This project provides
multi-machine agent coordination primitives — swarm dispatch, file transfer,
config drift detection, and fleet health monitoring. It is intentionally
stdlib-only and focused on the mesh coordination problem.

---

## Before You Start

1. **Read the design philosophy:** Every module must be independently
   importable, thread-safe, and stdlib-only. If your contribution introduces a
   third-party runtime dependency, it will be rejected unless there is an
   extraordinary justification.
2. **Open an issue first:** For new modules, breaking changes, or
   architectural questions. Bug fixes and documentation improvements do not
   require an issue.
3. **Check existing issues:** Someone may already be working on the same thing.
4. **Understand the repo state:** This is a skeleton repo in formalization. The
   README lists planned modules that may not yet exist. Check `src/` before
   assuming a file is present.

---

## Development Setup

```bash
# Clone
git clone https://github.com/hummbl-io/hummbl-mesh.git
cd hummbl-mesh

# Create virtual environment
python -m venv .venv
source .venv/bin/activate  # Linux/macOS
# .venv\Scripts\activate     # Windows

# Install with test dependencies (once pyproject.toml exists)
pip install -e ".[test]"

# Run tests
python -m pytest tests/ -v
```

> **Note:** The repo is currently a skeleton. `src/`, `tests/`, and `examples/`
> contain `.gitkeep` only. Once `pyproject.toml` and source modules are added,
> the setup above will work as written.

---

## What We're Looking For

### High Priority

- **Source module implementation** — the README lists 5 planned modules
  (`dispatch.py`, `transfer.py`, `drift.py`, `health.py`, `inventory.py`) that
  need to be extracted from founder-mode scripts and formalized.
- **Documentation** — the 3 planned docs (`docs/architecture.md`,
  `docs/machine-profiles.md`, `docs/sync-protocol.md`) need to be written.
- **Test coverage** — every module needs tests covering normal operation,
  failure modes, and edge cases.
- **Bug fixes** in existing files (CI, gitignore, docs).

### Medium Priority

- **Machine profile schemas** — structured definitions for per-machine
  capabilities and constraints.
- **Drift detection rules** — configurable rules for what constitutes drift
  across mesh nodes.
- **Health check extensibility** — composable health probes for different
  machine types.

### Low Priority / Likely Rejected

- **New dependencies** — almost certainly rejected. The stdlib-only constraint
  is non-negotiable.
- **Third-party SSH libraries** (e.g., paramiko) — use system SSH via
  `subprocess` instead.
- **Dashboards or UIs** — out of scope. This is a library, not an application.
- **Configuration management features** — drift detection reports, it does
  not enforce desired state. Use Ansible/Salt for enforcement.

---

## Pull Request Process

1. **Branch naming:** `type/description` — e.g.,
   `feat/dispatch-ssh-fanout`, `fix/transfer-checksum-verification`
2. **Commit format:** Conventional Commits — `fix:`, `feat:`, `docs:`,
   `test:`, `refactor:`, `chore:`, `ci:`
3. **PR description:** Include:
   - What changed and why
   - Test plan (commands you ran)
   - Any breaking changes
4. **CI must pass:** Docs lifecycle validation runs on every PR.
5. **One concern per PR:** Do not bundle unrelated changes.
6. **No direct pushes to `main`:** PRs only. CI must be green before merge.

---

## Code Standards

### Python

- Python 3.11+ syntax only
- Type hints required for public functions
- Docstrings: Google style
- No `print()` statements in production code — use logging or the
  coordination bus
- SSH/SCP/rsync invocations via `subprocess` — never shell=True with
  user-controlled input

### Testing

- Every new module needs tests in `tests/`
- Every bug fix needs a regression test
- Transfer verification tests must cover checksum mismatch scenarios
- Drift detection tests must confirm read-only behavior (no state mutation)

### Documentation

- Every public function needs a docstring with:
  - What it does (one sentence)
  - Args and types
  - Returns and types
  - Raises (if applicable)
  - One code example

---

## Module Design Checklist

If you're proposing a new module, verify it meets these criteria:

- [ ] Solves a problem that existing modules do not solve
- [ ] Can be used independently (no required imports from other hummbl-mesh
  modules unless explicitly declared)
- [ ] Does not require third-party packages at runtime
- [ ] Uses system SSH/SCP/rsync via `subprocess` for remote operations
- [ ] Has clear production evidence or a realistic mesh scenario where it
  would be needed
- [ ] Is thread-safe or documents when it is not
- [ ] Has tests covering: normal operation, failure modes, edge cases

---

## Questions?

- **Technical:** Open an issue with the `question` label
- **Security:** See [SECURITY.md](SECURITY.md) — do not open public issues for
  security concerns
- **General:** Reach out on the HUMMBL coordination bus

---

**License:** MIT OR Apache-2.0. By contributing, you agree that your
contributions will be licensed under the same dual license.
