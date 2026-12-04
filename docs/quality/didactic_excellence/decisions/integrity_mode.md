# Integrity Mode Assessment and Compensating Controls

- **Mission**: ARGESIM v11.0 (`M8`-`M14`) Didactic Excellence, Scientific Depth and Visual Engineering Revision
- **Recorded Launch Setting**: `Integrity mode: development` (`ORIGINAL_REQUEST.md`)
- **Host Settings Observed** (`~/.gemini/antigravity-cli/settings.json`):
  - `allowNonWorkspaceAccess: true`
  - `permissions.allow: ["command(*)", "command(python3 /tmp/cw-patch.py)"]`
  - `model: "Orchestrator (Neon)"`

## 1. Honest Assessment

1. `ORIGINAL_REQUEST.md` records `Integrity mode: development` at mission launch, and the active Antigravity Teamwork runtime does not expose a mid-session mechanism to retroactively toggle host-level Teamwork integrity flags.
2. In a scientific textbook and research-software project, `development` integrity mode is weaker than an isolated strict production/acceptance mode because:
   - Host settings allow broad command execution (`command(*)`) and non-workspace reads (`allowNonWorkspaceAccess: true`).
   - Mid-session subagent workers inherit workspace permissions unless constrained by disjoint file ownership, git worktrees, or CLI `--sandbox --mode plan`.
3. Per Section 0, Section 1, Follow-up instructions, and Section 20, this limitation MUST NOT be masked or misreported as a higher configured integrity mode.

## 2. Compensating Independent-Verification Controls

To achieve scientific and editorial assurance equivalent to strict high-integrity acceptance under `Integrity mode: development`:

1. **Strict Role Separation**:
   - Author Teams I-III, Visual Engineering Team, Computational Laboratory Team, and Integration/Publication Team are strictly separated from the 12 Specialist Reviewers (`A`-`L`) and Teamwork Adversarial Roles (`Critic`, `Challenger`, `Auditor`, `Success Auditor`).
   - No authoring agent may approve or close its own work (`fixed != verified`).
2. **CLI Sandbox & Read-Only Reviewer Enforcement**:
   - All 12 Specialist Reviewers (`reviewer_a_math` .. `reviewer_l_repro`) are configured with `tools: [read_file]` and MUST be dispatched in read-only mode (`--sandbox --mode plan` when invoked via `agy -p`, or explicit read-only contract when invoked via `invoke_subagent`).
3. **Cross-Model Diversity Where Supported**:
   - Whenever `Author Team` runs on a Gemini-family model, critical independent reviews (`Reviewer A`, `B`, `C`, `E`, `H`, `Critic`, `Success Auditor`) use a distinct model family (e.g., `claude-opus-5-5-high`) or an independent high-reasoning session (`gemini-4-neon-xhigh` / `/boost` adversarial loop), logging exact `reviewer_model` IDs on every finding and review record.
4. **Blind Reconstruction Without Source Access (`W03` & `W04`)**:
   - `W04` algorithm reconstruction agents receive *only* textbook excerpts and documented prerequisites in an isolated workspace/context, explicitly withholding `argesim_benchmarks/solvers/**` and `labs/**/impl.*`.
5. **Machine-Validated Evidence & Commit Traceability**:
   - Every finding conforms to `docs/quality/didactic_excellence/findings/schema.json` (23 required fields, `P0`-`P3`, 9 lifecycle states) and cannot reach `verified` without non-null `fixing_commit`, `verification_commit`, and independent verifier signoff.
   - `Auditor` verifies raw execution logs, `SHA256SUMS`, git commits, and test outputs against disk artifacts; `Success Auditor` independently verifies the complete Section 20 Definition of Done before M14 release authorization.
6. **Hardware-Aware Compute Serialization**:
   - Verified host has `2` physical cores / `4` logical CPUs and `7.62` GiB RAM. All heavy Docker XeLaTeX builds, `run_quality_gates.py`, C++20 builds, and PyTorch SciML runs are serialized with `OMP_NUM_THREADS=1`, `OPENBLAS_NUM_THREADS=1`, `MKL_NUM_THREADS=1`.
