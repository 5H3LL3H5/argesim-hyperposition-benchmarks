# WP-M10-AGY-01 Real Bounded End-to-End Verification Evidence

All artifacts in this directory were produced by **real, unmocked** executions
under disk-backed `TMPDIR` (`/home/lstenzel/.cache/argesim-tmp/b992c7f5-4a8b-4222-8eae-148b47762895/wp_m10_agy_01`)
and `resource_controller.py` admission enforcement (zero mocked specialist outputs,
zero dry-run substitutions):

1. **Real Native `agy 1.5.24` Specialist Invocation (`real_agy_ch05_reviewer_a.json`)**:
   - Invoked `/home/lstenzel/.local/bin/agy -p ... --agent reviewer_a_math --sandbox --mode plan --settings '{"permissions":{"allow":["read_file(*)"]}}' --model claude-sonnet-5-5-medium --print-timeout 120s --output-format json --add-dir /home/lstenzel/teamwork_projects/argesim_hyperposition_benchmarks`.
   - `status: "SUCCESS"`, `returncode: 0`, `duration_seconds: 50.79`, `read_only_enforced: true`, `substantive_evidence_verified: true`.
   - Independently recomputed `ch05_ode_explizit.tex` Euler/Heun/RK4/Stoermer-Verlet values and surfaced concrete P2/P3 mathematical findings (L155-168 theorem `h <= h_0` / tube Lipschitz hypotheses, L150 unproved RK Lipschitz induction, L76-99 scalar-only order derivation, L367 citation, L271 1001 vs 1000 step count).

2. **Real Bounded Chapter Audit (`real_w01_ch05_audit.json`)**:
   - Executed `python3 tools/review_workflows/dispatch_workflow.py --workflow W01 --chapter I.5 --role reviewer_a_math --review-mode agy_headless --model claude-sonnet-5-5-medium --execute`.
   - `run_id: "w01_c147dc63_e3f6d1c2"`, `status: "pass"`, `substantive_evidence_verified: true`, 34/34 chapters discovered, 142/142 exercises aligned with `appE_*`, 113/113 BibTeX keys verified, plus captured real `reviewer_a_math` output.

3. **Real Bounded End-to-End `W09` Delta Review (`real_w09_c455e70_bd912e3.json` & `real_agy_w09_reviewer_i.json`)**:
   - Executed `python3 tools/review_workflows/w09_main_delta_review.py --base c455e70 --head bd912e3 --role reviewer_i_leitbeispiel --model claude-sonnet-5-5-medium --execute`.
   - `run_id: "w09_bd912e3e_b60229ed"`, `status: "pass"`, `review_status: "completed"`, `substantive_evidence_verified: true`, `changed_files_count: 35`, `W01`/`W02`/`W04`/`W06`/`W08` executed, `W07` routing clean, and real separate `agy reviewer_i_leitbeispiel` (`duration_seconds: 20.97`) identified 2 concrete P2 continuity observations (`ch33` L12 vs L31 disturbance scenario note; `ch02` L352/L460-464 `tab:I_2_energie` LB-05 row).

4. **Real Release-Gate Rejections (`real_gdid08_rejection.json` & `real_w10_rejection.json`)**:
   - Executed `run_didactic_gates.py --gate G-DID-08` -> `overall_status: "FAIL"` (missing `*pdf*.json` visual inspection reviews).
   - Executed `dispatch_workflow.py --workflow W10 --execute` -> `status: "fail"`, `release_verdict: "FAIL"` (`G-DID-02`, `03`, `05`, `06`, `07`, `08` FAIL, 133 open findings, missing adversarial signoffs).

5. **Real Bounded Blind Algorithm Reconstruction `W04` (`real_w04_ch05_blind_review.json` & `real_agy_w04_reviewer_h.json`)**:
   - Executed `python3 tools/review_workflows/dispatch_workflow.py --workflow W04 --chapter I.5 --role reviewer_h_student --review-mode agy_headless --model claude-sonnet-5-5-medium --execute` inside an isolated `$TMPDIR/w04_real_tmp/blind_workspace` staging ONLY `bundles/I_5/{algorithm_spec.md,prerequisites.md}` and `.agents/agents/reviewer_h_student.md` (with `REPO_ROOT`, `argesim_benchmarks/solvers/**`, and `labs/**/impl.*` strictly excluded from `cwd` and `--add-dir`).
   - `run_id: "w04_2a89180e_d24f5999"`, `status: "pass"`, `isolation_clean: true`, `substantive_evidence_verified: true`, `duration_seconds: 18.24`, and real separate `agy reviewer_h_student` surfaced 9 concrete blind student-reconstruction findings (`H-I5-001`..`H-I5-009`: Butcher tableau shape/row-sum validation, `t_end - t` clamping tolerance, `k_i` finiteness/error contract, `max_steps` boundary, `t0 = t_end` handling, `accepted_steps = n` naming mismatch, undefined `\glref` targets, missing worked numerical example, and empty-sum/`f` dtype contract).
