# ARGESIM v11.0 Persistent Review Workflows (`W01`-`W10`) & Project Control

## Goldstandard

Start with the existing deterministic tool. Use an agent only for a decision
that needs judgment, such as whether a numerical claim follows from its evidence.
Fix a defect at the first producer that knows the required inputs and controls
the output. Add a branch or check only for an observed failure that existing
checks miss.

**v12 example.** From a clean checkout of the accepted source commit, run
`python3 scripts/build_studienbuch.py --volume all --output-dir DIR` to build
all four PDFs once in an empty staging directory. Reuse PDFs in `package_existing`
only with a receipt from the actual successful render that binds that source
commit to the hashes of those PDFs. A freshly computed manifest records the
bytes on disk. It cannot establish which source was compiled. At the prototype
base, `docs/ARGESIM_Buchstand.json` records v11.1 while v12.0 is required.

At handoff, check once that the delivered bytes match the evidence for the
accepted candidate. Carry those exact staged files and evidence into the next
step. W10/#132 independently checks release evidence and signed acceptance.
[Release acceptance](w10_final_release_acceptance.py)

For each immediate improvement, the reviewer cites the repository path and
function or section, the observed problem, and where to fix it. Group the findings
for one implementation pass. If an exception prevents the normal path, name
the blocked operation and the specific missing input, evidence, or decision.

For v12, apply the [Harness rules](../../docs/quality/didactic_excellence/v12/harness.md) before authoring, reviewing or publishing.

### Reviewer impact check

Before passing a fix for a confirmed transferable claim about model or
algorithm semantics, source or rights, quantities or units, guarantees, or a
shared or generated figure, name the broken assumption, the observable or
invariant that exposed it, and its source anchor. Local typos and page breaks
are outside this procedure.

Start with existing W09 path impact. Use one Git or `rg` search for the exact
IDs or labels and their reverse references, one to three semantic aliases
from the source or code, and the contrast term that exposed the mismatch.
Inspect current direct consumers, including the chapter, worked example,
exercise and solution, figure source and caption, appendices, reference
implementation and tests where relevant. Follow one further hop only for a
new concrete alias or anchor, then stop.

In the review receipt, bind the exact revision and record the scope and
exclusions. Classify each relevant consumer as **matching defect**, **already
right**, **historical or separately scoped**, or **unverified**. Fix only
matching defects. A contradicting current consumer or missing decisive
evidence blocks the affected PASS. Report unverified coverage explicitly
and limit any partial PASS to the proven scope. A green W09 or an empty
search cannot establish semantic correctness. The independent reviewer
makes that judgment on the bounded delta without a whole-book rebuild.

## Modules

Pure 7-bit ASCII, zero-extra-dependency (Python `>=3.10`, optional PyYAML `6.0.3`
with strict fallback) workflow, resource-control, and forecasting engine for the
ARGESIM `v11.0` Revision (`M8`-`M14`).

- `resource_controller.py`: Dynamic 4-tier host admission controller (`GREEN`,
  `YELLOW`, `ORANGE`, `RED`) with file-backed cross-process persistent
  `>= 120 s` recovery hysteresis (`ARGESIM_RESOURCE_STATE_FILE` or the state
  file under the selected scratch root),
  `/tmp` `tmpfs` usage telemetry, disk-backed `TMPDIR` capacity validation,
  and `build_controlled_env(...)` enforcing `TMPDIR`, `TMP`, `TEMP`, and
  single-thread BLAS variables (`OMP_NUM_THREADS=1`, `OPENBLAS_NUM_THREADS=1`,
  `MKL_NUM_THREADS=1`).
- `common.py`: 23-field finding schema + `fixed != verified` transition validator
  + evidence-preserving deduplication; 10-field coverage + 15-criterion
  sufficiency validator; 12-field figure registry validator; 15-field
  Leitbeispiel spec validator; `StrictYamlLoader` + `validate_execution_plan_dag`;
  `fcntl` serialized heavy lock; `agy -p --agent <role> --sandbox --mode plan`
  dispatcher with per-session `--settings '{"permissions":{"allow":["read_file(*)"]}}'`
  and `verify_review_substantive_evidence(...)` (banning exit-0-only or
  metadata-only acceptance).
- `dispatch_workflow.py`: Unified typed dispatcher for `W01`-`W10` and `G-DID`
  (`--chapter`, `--role`, `--base`, `--head`, `--gate`, `--resume-run`,
  `--review-mode`, `--dry-run`, `--execute`) with persistent `run_id`, git
  commit/evidence binding, and durable checkpoint/resume under
  `docs/quality/didactic_excellence/runs/<run_id>/`.
- `project_control.py`: Reusable `validate-dag`, `check-drift`, `reconcile`
  (single-writer `progress.json` reconciliation preserving historical
  checkpoints), and `forecast` (dynamic resource-aware critical-path &
  remaining-work forecasting engine emitting `forecast/forecast_latest.{json,md}`).
- `w01_full_chapter_audit.py`: Dynamic discovery of all 34 canonical chapters, 3
  frontmatter files, and 12 appendices; `--chapter` and `--role` filtering;
  exercise-to-`appE_*` alignment and BibTeX citation checks.
- `w02_leitbeispiel_continuity.py`: `LB-01`..`LB-09` canonical spec discovery &
  Band I/II/III chapter-prose continuity matrix.
- `w03_mathematical_reconstruction.py`: Proof/derivation reconstruction harness
  and `/boost` escalation ledger.
- `w04_algorithm_reconstruction.py`: Blind textbook algorithm bundle extractor
  (strictly excluding `argesim_benchmarks/solvers/**` and `labs/**/impl.*`) +
  isolated `python3 -I -B` test runner.
- `w05_figure_audit.py`: Audits `book/figures/**` and all `114` legacy `.svg`
  files under `docs/lehrbuch/`.
- `w06_laboratory_audit.py`: Audits all `20` 11-part `labs/*` and
  `labs/_mini_experiments/*` (`SHA256SUMS` + isolated `python3 -I -B`).
- `w07_review_fix_reverify.py`: Disjoint file ownership, `git worktree`
  isolation plans, affected test mapping, and independent re-verification. Its
  overlap check uses literal work-package footprints, not the coordination
  ledger `docs/quality/didactic_excellence/file_ownership.json`.
- `w08_pdf_page_audit.py`: Serialized PDF rendering & page-batch manifests.
- `w09_main_delta_review.py` (with `w09_incremental_main_review.py` alias):
  Incremental main delta-review orchestrator validating git refs and ancestry,
  running `git diff -M --name-status` (renames, deletions, frontmatter/macros,
  conservative fallback, transitive `didactic_graph.json` traversal, verified
  finding regression detection), dispatching workflows + fresh specialist
  contexts -> `W07` -> `G-DID`, deduplicating via `dedup_key`, and tracking
  `w09_last_reviewed.json` (impact analysis alone NEVER sets
  `review_status == "completed"`).
- `w10_final_release_acceptance.py` & `run_didactic_gates.py`: Evaluates
  Gates 1-5, `G-DID-01`..`G-DID-08`, `ARGESIM_Buchstand.json`, findings closure,
  and adversarial signoffs.

## Native AGY (`1.5.24`) Discovery & Limitations

Empirical verification (`docs/quality/didactic_excellence/decisions/agy_workflow_inspection.md`):
- `.agents/skills/<name>/SKILL.md` is the active native slash-command discovery
  directory in `agy 1.5.24` (`.agents/workflows/*.md` and `.gemini/workflows/*.md`
  do NOT expand slash commands in `agy 1.5.24`, and no `agy workflow` CLI
  subcommand exists).
- Registered native slash skills: `/w01-chapter-audit` .. `/w10-release-acceptance`
  and `/didactic-gates`.
- Specialist contexts run via `agy --add-dir <repo> -p --agent <role> --sandbox --mode plan --settings '{"permissions":{"allow":["read_file(*)"]}}' --output-format json`
  with disk-backed `TMPDIR` (never mutating host `~/.gemini/antigravity-cli/settings.json`).

## Verified CLI Examples

Choose an existing owner-only, authorized disk-backed directory outside the
checkout for `ARGESIM_TMPDIR_ROOT`. The controller's default is under the current
home directory; the `/home/lstenzel/...` path in the operational decision is
host-specific. Do not use a shared `/tmp` or bypass resource admission. Pass
`--tmpdir` to the dispatcher to use the same explicit scratch directory.

```bash
: "${ARGESIM_TMPDIR_ROOT:?Set this to an authorized private disk-backed scratch root}"
TMPDIR="$(mktemp -d "$ARGESIM_TMPDIR_ROOT/cli_run.XXXXXX")" || exit 1
export TMPDIR TMP="$TMPDIR" TEMP="$TMPDIR"

# Resource telemetry (including /tmp tmpfs & disk-backed TMPDIR)
python3 tools/review_workflows/resource_controller.py --status --json

# Unified workflow dispatcher (dry-run vs execute + specialist role)
python3 tools/review_workflows/dispatch_workflow.py --workflow W01 --chapter I.5 --tmpdir "$TMPDIR" --dry-run --json
python3 tools/review_workflows/dispatch_workflow.py --workflow W01 --chapter I.5 --role reviewer_a_math --tmpdir "$TMPDIR" --execute --json

# Incremental main delta-review (impact-only vs full specialist orchestration)
python3 tools/review_workflows/w09_main_delta_review.py --base c455e70 --head bd912e3 --json
python3 tools/review_workflows/w09_main_delta_review.py --base c455e70 --head bd912e3 --role reviewer_i_leitbeispiel --execute --json

# Resume interrupted or resource_deferred run
python3 tools/review_workflows/dispatch_workflow.py --resume-run <run_id> --tmpdir "$TMPDIR" --execute --json

# Project control (strict YAML/DAG, drift check, reconcile, forecast)
python3 tools/review_workflows/project_control.py validate-dag --json
python3 tools/review_workflows/project_control.py check-drift --json
python3 tools/review_workflows/project_control.py forecast --write --json
```

## CI & Event-Driven Main Integration

`.github/workflows/didactic-delta-review.yml` runs on `pull_request` (`main`),
`push` (`main`), and `workflow_dispatch` (`base_sha`, `head_sha`), ignoring
generated `docs/quality/didactic_excellence/{evidence,reviews,forecast,runs}/**`
paths, deduplicating via `concurrency`, running lightweight hosted checks (ASCII,
strict YAML/DAG, W09 impact, bounded unit tests), and explicitly marking local
`agy` / Docker PDF workloads as `resource_deferred` without triggering
`cp2-qss-langlauf.yml`.
