# WP-M10-AGY-01 Independent Verification Report

- **Verdict**: `CHANGES_REQUESTED`
- **Work Package**: `WP-M10-AGY-01` (Native AGY Review Workflow Integration, W09 Delta Orchestration, Persistent Resource Controller, Project-Control Engine, Bounded Real E2E Evidence)
- **Verification Roles**: Reviewer F (Architecture & Integration), Reviewer L (Reproducibility, CLI & CI), Reviewer A/C (Numerical, Didactic & Blind Reconstruction Boundaries)
- **Target Branch / Commit**: `rev/m9-leitbeispiele` at `2a89180ed563d4221c633b98c28ffc72ebbe6142`
- **Verification Date (UTC)**: `2026-12-05`
- **Host Settings Integrity**: `~/.gemini/antigravity-cli/settings.json` verified untouched; all commands executed under disk-backed `TMPDIR=/home/lstenzel/.cache/argesim-tmp/b992c7f5-4a8b-4222-8eae-148b47762895/wp_m10_agy_01_verif`.

---

## 1. Executive Summary

The `WP-M10-AGY-01` implementation demonstrates strong engineering across `resource_controller.py`, `project_control.py`, `.agents/skills/*/SKILL.md`, `.github/workflows/didactic-delta-review.yml`, `common.py`, and the captured real bounded E2E evidence under `docs/quality/didactic_excellence/evidence/wp_m10_agy_01/`. All 76 targeted unit tests and all static/traceability/ASCII/ruff checks pass.

However, independent empirical and code-level verification identified **two blocking defects** that prevent `VERIFIED_ACCEPTED`:

1. **Blocking (W04 Blind Reconstruction + `agy` Discovery Failure)**: `tools/review_workflows/dispatch_workflow.py` (lines 355-360, 403-417) invokes `agy` with `cwd=blind_dir` and `add_dirs=[blind_dir]` inside `controlled_tmp`, without staging `.agents/agents/<role>.md` into the isolated blind workspace. Empirically verified against `agy 1.5.24`: `agy --add-dir "$TMPDIR/blind_probe" --agent reviewer_h_student ...` fails immediately with `EXIT=1` and `error: unknown agent "reviewer_h_student" (no custom agents are available)`. In addition, if `--chapter` is omitted on `W04`, `blind_dir = Path(gen[0]["bundle_dir"])` exposes only the first generated bundle (`gen[0]`) instead of all extracted chapter bundles.
2. **Blocking (W09 `--resume-run` Contract Mismatch)**: `tools/review_workflows/w09_main_delta_review.py` (lines 491-626, 640-662) does not load `checkpoint.json` until line 624 -- after `base_ref`, `head_ref`, `impact_bundle`, `selected_roles`, `selected_workflows`, and `dedup_key` have already been computed -- and `_checkpoint_now` does not persist `selected_roles`, `selected_workflows`, or `evaluate_gates`. Running `w09_main_delta_review.py --resume-run <run_id> --execute` as documented in `.agents/skills/w09-main-delta-review/SKILL.md` without re-passing `--base`, `--head`, and `--role` silently evaluates the wrong commit range and role set.

One additional **non-blocking observation** was noted in `dispatch_workflow.py` (lines 377-390, 449-450): when `--role` is supplied with `--review-mode local_deterministic --execute`, specialist reviews are executed in `dry_run=True` (`substantive_evidence_verified: false`) while the top-level result still emits `substantive_evidence_verified: true` if `wf_status` is `pass`/`gap_detected`.

---

## 2. Detailed Audit by Checklist Area

### 2.1 Empirical `agy 1.5.24`, Native Skills, Dispatcher & CI

- **CLI & Builtin Skills Alignment**:
  - `agy --version` confirmed `1.5.24`.
  - Cross-checked `docs/quality/didactic_excellence/decisions/agy_workflow_inspection.md` against `agy --help` and builtin skills under `/home/lstenzel/.gemini/antigravity-cli/builtin/skills/{agy-customizations,antigravity_guide,run-workflow}/SKILL.md` (plus `agy-customizations/docs/{skills,json_configs}.md` and `antigravity_guide/references/cli.md`).
  - Confirmed zero invented slash commands or settings keys, zero mutation of `~/.gemini/antigravity-cli/settings.json`, and accurate documentation of `.agents/skills/<name>/SKILL.md` replacing deprecated `.agents/workflows/*.md`.
- **Native Skills & Agent Registry**:
  - Verified all 11 skills under `.agents/skills/` (`didactic-gates`, `w01-chapter-audit` through `w10-release-acceptance`) exist, are pure 7-bit ASCII, and carry valid lowercase-hyphenated `name` and third-person `description` frontmatter.
  - Verified all 22 `.agents/agents/*.md` files (`reviewer_a_math`..`reviewer_l_repro`, authoring, and adversarial roles) are present.
- **GitHub Actions CI (`.github/workflows/didactic-delta-review.yml`)**:
  - Verified `paths-ignore` on both `pull_request` (`main`) and `push` (`main`) excludes `docs/quality/didactic_excellence/{evidence,reviews,forecast,runs}/**` to prevent CI recursion.
  - Verified `concurrency` deduplicates by `github.ref`, base SHA, and head SHA with `cancel-in-progress: false`, `permissions: contents: read`, disk-backed `RUNNER_TEMP`, `fetch-depth: 0`, and zero trigger of `.github/workflows/cp2-qss-langlauf.yml`.
  - Verified hosted CI runs only lightweight checks (`check_ascii.py`, `merge_revision_state.py`, `verify_traceability.py`, `project_control.py validate-dag`, `w09_main_delta_review.py` impact analysis, and 4 bounded `unittest` suites), emitting `local_heavy_or_agy_workloads: "resource_deferred"` when specialist roles or `W08` are impacted.
- **Dispatcher (`tools/review_workflows/dispatch_workflow.py`) & Substantive Gate (`common.py`)**:
  - `common.verify_review_substantive_evidence` (lines 1030-1082) enforces rejection of exit-0-only empty responses, `denied_actions`, `dry_run` / `resource_deferred` / `env_blocker` modes, brief responses without structured findings, and `metadata_only=True`.
  - **Defect Found (Blocking - W04 Blind Isolation & Agent Discovery)**:
    In `dispatch_workflow.py`:
    - Lines 356-360: `blind_dir = Path(gen[0]["bundle_dir"])` and `add_dirs = [blind_dir]`.
    - Lines 406-412: `cwd=blind_dir` and `add_dirs=[blind_dir]`.
    - Because `blind_dir` is created inside `controlled_tmp` (outside the repository), `.agents/agents/reviewer_h_student.md` is not present under `blind_dir` or any ancestor directory.
    - Empirical test executed on host:
      `agy --add-dir "$TMPDIR/blind_probe" --agent reviewer_h_student --sandbox --mode plan --print-timeout 15s -p "Reply OK" --output-format json`
      returned `EXIT=1` with `error: unknown agent "reviewer_h_student" (no custom agents are available)`.
    - Thus, the exact command documented in `.agents/skills/w04-blind-algo-reconstruction/SKILL.md` (`python3 tools/review_workflows/dispatch_workflow.py --workflow W04 --chapter I.5 --role reviewer_h_student --execute --json`) fails at runtime in `agy 1.5.24`.
    - Additionally, when `--chapter` is omitted, `gen[0]["bundle_dir"]` drops all remaining chapter bundles in `gen[1:]`.
  - **Non-Blocking Edge Case**:
    In `dispatch_workflow.py` lines 377-390 and 449-450, if `roles` is specified alongside `review_mode="local_deterministic"` and `execute=True`, specialist reviews run in `dry_run=True` (`substantive_evidence_verified=False`) while top-level `substantive_evidence_verified` is computed solely from `wf_status in {"pass", "gap_detected"}`.

### 2.2 Incremental `W09` Delta Orchestration & Resource Controller

- **`W09` (`tools/review_workflows/w09_main_delta_review.py`)**:
  - Correctly validates `base_ref` and `head_ref` via `git_rev_parse` and enforces ancestry via `git_is_ancestor` (lines 507-545), returning `status="fail"`, `review_status="invalid_baseline"` for invalid or non-ancestor refs.
  - Properly detects renames (`-M`), deletions, frontmatter/shared global macro changes (`SHARED_GLOBAL_TEX`, `book/canonical/notation*`, `book/canonical/bib_*`, `book/masters/**`, `book/figures/style.py`), transitive `didactic_graph.json` BFS `unlocks` edges, figure `input_data_paths`, and unmapped changes triggering `conservative_fallback_triggered`.
  - Never marks impact-only runs as `completed` (always `review_status="impact_analyzed_review_pending"` and `substantive_evidence_verified=False` at lines 575-591).
  - Deduplicates completed runs via SHA-256 `dedup_key` (lines 97-122, 594-618), skips already-verified roles on resume (lines 731-733), and only writes `w09_last_reviewed.json` when `review_status == "completed"` and `update_last_reviewed=True` (lines 862-875).
  - **Defect Found (Blocking - W09 `--resume-run` Parameter Restoration)**:
    In `run_w09` (lines 491-626, 640-662), `checkpoint.json` is not read until line 624, after `eff_base_ref`, `head_ref`, `impact_bundle`, `selected_roles`, `selected_workflows`, and `dedup_key` have already been computed. Furthermore, `_checkpoint_now` omits `roles_filter`, `workflows_filter`, and `evaluate_gates` from the saved payload. Invoking `w09_main_delta_review.py --resume-run <run_id> --execute` without repeating `--base`, `--head`, `--role`, and `--evaluate-gates` therefore fails to restore the interrupted run's configuration.
- **Resource Controller (`tools/review_workflows/resource_controller.py`)**:
  - Enforces 4-tier admission (`GREEN`, `YELLOW`, `ORANGE`, `RED`) with immediate downgrade on pressure spikes and `>= 120.0 s` continuous safer-state hysteresis stepping up at most `+1` tier per evaluation cycle.
  - Uses `fcntl.flock` + atomic `tempfile.mkstemp` / `os.replace` for cross-process state persistence (`state_path`), samples `/tmp` `tmpfs` usage (`sample_tmp_tmpfs_usage`), validates disk-backed `TMPDIR` capacity (`>= 1.0 GiB`) and non-`tmpfs` mount (`validate_tmpdir`), and propagates `TMPDIR`/`TMP`/`TEMP` + single-thread BLAS variables (`build_controlled_env`).
  - **Independent Subprocess CLI Proof in `$TMPDIR`**:
    1. Live host check: consecutive `resource_controller.py --status --json --state-file "$TMPDIR/rc_live.json" --tmpdir "$TMPDIR"` calls persisted `hysteresis_seconds: 120.0`, detected `/tmp` `is_tmpfs: true` (`fstype=tmpfs`), and validated `$TMPDIR` (`is_tmpfs: false`, `ok: true`).
    2. Isolated `/proc` hysteresis CLI proof across 3 separate subprocess invocations sharing `--state-file "$TMPDIR/rc_hyst.json"`:
       - Call 1 (`proc_orange`, `MemAvailable=1.0 GiB`): `effective_state=ORANGE`, `raw_state=ORANGE`, `safer_elapsed=0.0`.
       - Call 2 (`sleep 1`, `proc_green`, `MemAvailable=4.0 GiB`): `effective_state=ORANGE`, `raw_state=GREEN`, `safer_elapsed=0.008`, `limits={'max_workers': 1, 'max_light_tasks': 1, 'max_heavy_tasks': 0}`.
       - Call 3 (`sleep 1`, `proc_green`): `effective_state=ORANGE`, `raw_state=GREEN`, `safer_elapsed=9.083` (`>= 1.0`, `< 120.0`), `safer_since` preserved in `rc_hyst.json`.
    3. Live transition evidence in repo artifacts: `progress.json` (`2026-12-05T00:54:14Z`) recorded `effective_state=ORANGE`, `raw_state=GREEN`, `safer_state_elapsed_seconds=117.049`, and `forecast_latest.json` (`2026-12-05T00:54:24Z`, 10s later) recorded the `+1` tier step-up to `YELLOW`.

### 2.3 Reusable Project-Control Engine & Forecast Integrity

- Verified `tools/review_workflows/project_control.py` subcommands empirically:
  - `project_control.py validate-dag --json`: `status="pass"`, `work_package_count=30`, `edge_count=56`, `errors=[]`.
  - `project_control.py check-drift --json`: `status="clean"`, `drift_count=0`.
  - `project_control.py forecast --json` (read-only stdout check): `effective_state="GREEN"`, `remaining_work_duration_forecast.status="unknown"`, `events_analyzed=20`.
- Inspected `docs/quality/didactic_excellence/forecast/forecast_latest.{json,md}` and `progress.json`:
  - Progress cleanly separates `implemented` (`12/30 = 40.0%`), `verified_locally` (`11/30 = 36.67%`), and `release_ready` (`6/30 = 20.0%`).
  - Empirical calibrations separate active duration (`24098.0s`) from wait/queue duration (`1299.0s`) across 20 events and emit explicit `"unknown"` where uncalibrated (`ACT-M8-001`, wait on `ACT-M8-013`, and all 19 remaining uncalibrated WPs), with zero fabricated PERT estimates.
  - Schedule simulation respects DAG edges and `resource_controller` limits (`max_heavy_tasks=0` -> `heavy_gate_blocked=True`, `schedule_status="feasible_with_deferred_heavy_gates"`).

### 2.4 Captured Real Bounded E2E Evidence & Automated Verification

- **Captured E2E Evidence (`docs/quality/didactic_excellence/evidence/wp_m10_agy_01/`)**:
  - `real_agy_ch05_reviewer_a.json`: Real `agy 1.5.24` (`claude-sonnet-5-5-medium`, `50.79s`, `read_only_enforced: true`, `substantive_evidence_verified: true`) on `book/canonical/band1/ch05_ode_explizit.tex` at `c147dc63648b` (verified valid commit). Cross-checked directly against `ch05_ode_explizit.tex` lines 76-373: accurately verified RK order conditions, Heun Lipschitz constant, convergence proof, phase-plane energy `E_{n+1}/E_n = 1 + (h*omega)^2`, RK4/Euler hand calculations, and surfaced 4 real P2 and 3 real P3 findings (e.g., L157 missing `h <= h_0` / tube Lipschitz hypothesis, L150 unproved RK Lipschitz induction, L367 unverified Hubbard-Lundell attribution and undefined `W, D` / `a_7`, L271 `1001` vs `1000` step count).
  - `real_w01_ch05_audit.json`: Real `dispatch_workflow.py --workflow W01 --chapter I.5 --role reviewer_a_math --review-mode agy_headless --execute` (`34/34` chapters, `142/142` exercises aligned, `113/113` BibTeX keys verified, `substantive_evidence_verified: true`).
  - `real_w09_c455e70_bd912e3.json` & `real_agy_w09_reviewer_i.json`: Real `W09` run across valid git range `c455e70..bd912e3` (`35` changed files, `24` directly impacted chapters, `34` downstream unlocked via `gesamtausgabe.tex`, `W01`/`W02`/`W04`/`W06`/`W08` status `pass`, `W07` clean, `review_status: "completed"`). Real `reviewer_i_leitbeispiel` (`20.97s`) cross-checked directly against `ch33_mpc_kranregelung_c13.tex` (L12 vs L31 `-40 N` vs `{-750,-800,-850} N` scenario drift under `|u| <= 160 N`) and `ch02_phaenomene_zu_modellen.tex` (L352/L464 omitting LB-05 from prose/table despite step 4 in L428-449). Note: `evidence/wp_m10_agy_01/README.md` line 19 inaccurately lists `W05` as executed in this run (`W05` was not in `applicable_workflows` for `c455e70..bd912e3`).
  - `real_gdid08_rejection.json` & `real_w10_rejection.json`: Real gate rejections confirming `G-DID-08` fails on missing `*pdf*.json` reviews and `W10` returns `release_verdict: "FAIL"` with `substantive_evidence_verified: false` (`G-DID-02,03,05,06,07,08` FAIL, 133 open findings, missing adversarial signoffs).
- **Independent Sequential Verification Runs (All Passed)**:
  - `python3 scripts/check_ascii.py`: `PASS` (`2341 files checked (317 legacy allowlisted)`).
  - `~/.local/bin/ruff check --no-fix tests/ tools/`: `PASS` (`All checks passed!`).
  - `python3 scripts/merge_revision_state.py --check --require-synced`: `PASS` (`findings=22 coverage=5 traceability=7 figures=4`).
  - `python3 scripts/verify_traceability.py --check-files`: `PASS` (`48 record(s) across 7 file(s)`).
  - `python3 -m unittest tests.test_agy_workflow_integration tests.test_project_control tests.test_resource_controller tests.test_v11_workflows_and_state tests.test_preface_pendulum_hook tests.test_pr106_codex_energy tests.test_grand_revision_infra -v`: `Ran 76 tests in 13.488s -> OK`.

---

## 3. Required Fixes Before Acceptance

1. **Fix `W04` Blind Reconstruction Agent Discovery & Multi-Bundle Scoping (`tools/review_workflows/dispatch_workflow.py` & `w04_algorithm_reconstruction.py`)**:
   - Stage only the requested read-only role file(s) into an isolated blind workspace under `controlled_tmp` (e.g., `blind_workspace/.agents/agents/<role>.md` alongside extracted `blind_workspace/bundles/<chapter_id>/{algorithm_spec.md,prerequisites.md,bundle_manifest.json}`), pass `cwd=blind_workspace` and `add_dirs=[blind_workspace]`, and keep `REPO_ROOT` excluded from `add_dirs` so `argesim_benchmarks/solvers/**` and `labs/**/impl.*` remain unreachable.
   - Update `verify_blind_bundle_isolation` / prompt hints to support both single-chapter and multi-chapter `W04` runs without dropping `gen[1:]`.
   - Add a regression test in `tests/test_agy_workflow_integration.py` covering `dispatch_workflow(workflow="W04", chapters=["I.5"], roles=["reviewer_h_student"], review_mode="agy_headless", execute=True)` verifying `.agents/agents/reviewer_h_student.md` exists inside the isolated `--add-dir` workspace while `REPO_ROOT` is NOT in `--add-dir` and `verify_blind_bundle_isolation` stays clean.
   - Capture one real bounded `W04` blind reconstruction `agy` check (e.g., `--chapter I.5 --role reviewer_h_student`) under `evidence/wp_m10_agy_01/` (or confirm `agy --add-dir <blind_workspace> --agent reviewer_h_student` succeeds without `unknown agent`).
2. **Fix `W09` Standalone `--resume-run` Restoration (`tools/review_workflows/w09_main_delta_review.py`)**:
   - Load `checkpoint.json` before resolving `eff_base_ref`, `head_ref`, `selected_roles`, `selected_workflows`, and `evaluate_gates` when `resume_run_id` is provided, and persist `roles_filter`, `workflows_filter`, and `evaluate_gates` in `_checkpoint_now`.
   - Add a unit test in `tests/test_agy_workflow_integration.py` calling `w09_main_delta_review.run_w09(root=repo, runs_dir=runs_dir, resume_run_id=interrupted["run_id"], execute_reviews=True, ...)` WITHOUT re-passing `base_ref`, `head_ref`, or `roles_filter`.
3. **Minor Recommended Cleanups (Non-Blocking)**:
   - In `dispatch_workflow.py` (lines 449-450), if `roles` is non-empty under `local_deterministic`, do not set `substantive_evidence_verified=True` while specialist reviews were only dry-run.
   - In `docs/quality/didactic_excellence/evidence/wp_m10_agy_01/README.md` line 19, remove `W05` from the list of workflows executed in `real_w09_c455e70_bd912e3.json` (which executed `W01`/`W02`/`W04`/`W06`/`W08`).

---

## Re-Verification Addendum (4b619b3)

- **Re-Verification Verdict**: `VERIFIED_ACCEPTED`
- **Inspected Fix Commit**: `4b619b3acbfc80669d9aeb4617a58f6db8ab6b47` on `rev/m9-leitbeispiele`
- **Re-Verification Date (UTC)**: `2026-12-05`

### 1. Verification of Resolved Defects

1. **`W04` Blind Workspace Isolation & `agy` Agent Discovery (`tools/review_workflows/dispatch_workflow.py`)**:
   - Verified lines 293-299, 362-421, 437-465: `dispatch_workflow` stages extracted chapter bundles under `<controlled_tmp>/blind_workspace/bundles/` and copies only `<role>.md` into `<controlled_tmp>/blind_workspace/.agents/agents/` (cleaning `.agents/agents` per role), passing `cwd=blind_workspace` and `add_dirs=[blind_workspace]`.
   - Verified `REPO_ROOT`, `argesim_benchmarks/solvers/**`, `labs/**/impl.*`, and `tests/` are strictly excluded from `cwd` and `--add-dir`; `verify_blind_bundle_isolation` runs on `bundles_root`, and `unexpected_entries` rejects anything outside `{"bundles", ".agents"}`.
   - Verified multi-bundle `W04` runs pass all `blind_bundle_dirs` into `_default_specialist_prompt` and `specialist_executor`.
   - Regression test `test_w04_blind_workspace_stages_only_requested_agent_and_all_bundles` (`tests/test_agy_workflow_integration.py:427-490`) passes.
2. **Real Bounded `W04` E2E Evidence (`docs/quality/didactic_excellence/evidence/wp_m10_agy_01/`)**:
   - Inspected `real_w04_ch05_blind_review.json` (`run_id="w04_2a89180e_d24f5999"`, `status="pass"`, `isolation_clean=true`, `substantive_evidence_verified=true`) and `real_agy_w04_reviewer_h.json` (`agy 1.5.24`, `claude-sonnet-5-5-medium`, `duration_seconds=18.24`, `returncode=0`).
   - Confirmed genuine `agy` discovery of `reviewer_h_student` inside `blind_workspace` and 9 substantive blind student-reconstruction findings (`H-I5-001`..`H-I5-009`: Butcher tableau shape/row-sum contract, `t_end - t` clamping tolerance, `k_i` finiteness/error contract, `max_steps` boundary, `t0 = t_end` / `h_nom <= 0` handling, `accepted_steps = n` naming, undefined `\glref` / missing `Phi = sum b_i*k_i` link in `prerequisites.md`, missing concrete Butcher tableau/worked example, empty-sum `i=1` and `f` dtype contract) directly matching `alg:I_5_erk` (`ch05_ode_explizit.tex:379-397`) with zero solver leakage.
3. **`W09` Standalone `--resume-run` Restoration (`tools/review_workflows/w09_main_delta_review.py`)**:
   - Verified lines 491-518, 675-677, 940-944: `run_w09` loads `checkpoint.json` before resolving `eff_base_ref`, `eff_head_ref`, `impact_bundle`, `selected_roles`, `selected_workflows`, and `dedup_key`, restores `base_ref`, `head_ref`, `roles_filter`, `workflows_filter`, and `evaluate_gates` when omitted, and persists them in `_checkpoint_now`; CLI `--head` defaults to `None` so `--resume-run` preserves checkpoint `head_commit`.
   - Regression test `test_standalone_w09_resume_restores_checkpoint_without_repeating_args` (`tests/test_agy_workflow_integration.py:709-840`) passes after advancing `HEAD`.
4. **Non-Blocking Cleanups Verified**:
   - `dispatch_workflow.py:498` sets `substantive_verified = (not roles) and (wf_status in {"pass", "gap_detected"})` under `local_deterministic` (covered by `test_local_deterministic_with_roles_never_reports_substantive_verified`).
   - `docs/quality/didactic_excellence/evidence/wp_m10_agy_01/README.md` corrected (`W05` removed from W09 summary; `W04` E2E evidence documented).

### 2. Re-Run Automated Verification Results (`4b619b3`)

- `python3 scripts/check_ascii.py`: `PASS` (`2344 files checked (317 legacy allowlisted)`).
- `~/.local/bin/ruff check --no-fix tests/ tools/`: `PASS` (`All checks passed!`).
- `python3 scripts/merge_revision_state.py --check --require-synced`: `PASS` (`findings=22 coverage=5 traceability=7 figures=4`).
- `python3 scripts/verify_traceability.py --check-files`: `PASS` (`48 record(s) across 7 file(s)`).
- `python3 -m unittest tests.test_agy_workflow_integration tests.test_project_control tests.test_resource_controller tests.test_v11_workflows_and_state tests.test_preface_pendulum_hook tests.test_pr106_codex_energy tests.test_grand_revision_infra -v`: `Ran 79 tests in 13.669s -> OK`.
