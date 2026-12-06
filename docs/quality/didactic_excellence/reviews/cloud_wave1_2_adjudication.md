# Independent Adjudication Report: Cloud Wave-1 & Wave-2 Pilot Reports

- **Run ID**: `b992c7f5-4a8b-4222-8eae-148b47762895` (Queue Pos 10B)
- **Role**: Independent Non-Authoring Cloud Pilot Adjudicator (Reviewers `A/C/E/G/H/J`)
- **Date (UTC)**: `2026-12-05T02:15:00Z`
- **Repository Snapshot Context**:
  - Wave-1 commit: `630c4252557f0dd942cc3a825a1b751da4c0bf90`
  - Wave-2 commit: `c147dc63648b22917aa69596dae333eb1797b476`
  - Local working authority commit: `2a89180` (verified `git diff c147dc6 HEAD -- book/canonical/ labs/ argesim_benchmarks/` is empty: zero changes in reviewed textbook/lab/solver files)
- **Strict Isolation**: Read-only toward `/home/lstenzel/teamwork_projects/argesim_hyperposition_benchmarks`; no repo writes, no Docker PDF builds, no full `unittest discover`, no GitHub Actions dispatches.
- **Companion Machine-Readable Output**: `/home/lstenzel/.cache/argesim-tmp/b992c7f5-4a8b-4222-8eae-148b47762895/cloud_wave1_2_adjudicated_findings.json`

---

## 1. Executive Summary & Task Verdicts

All 7 Issue `#107` Cloud Pilot reports (`3` Wave-1 @ `630c425`, `4` Wave-2 @ `c147dc6`) were independently verified against repository sources, `findings_db_v11.json` (133 baseline entries), `mission.md`, `legacy_svg_audit.json`, `m4_sciml_operator_study.json`, `crane_c13.py` execution, and primary web bibliographic records.

| # | Comment ID | Task ID | Commit | Verdict | New Findings | Mapped Existing / Updates |
|---|---|---|---|---|---|---|
| 1 | `7428131803` | `CLOUD-W03-M10-PILOT-01` | `630c425` | `accepted_with_modifications` | `V11-CLOUD-001` (P2), `V11-CLOUD-002` (P2) | `V11-PR106-001` (`CLOUD-W03-PREC-01`) |
| 2 | `7428207157` | `CLOUD-W04-ALGO-PILOT-01` | `630c425` | `accepted_with_modifications` | `V11-CLOUD-003` (**P1**), `V11-CLOUD-004` (P2, narrowed) | `M8-B1A-016`, `M8-B1B-008`, `M8-B3B-007` |
| 3 | `7428281356` | `CLOUD-READONLY-BIB-NO-01` | `630c425` | `accepted_with_modifications` | `V11-CLOUD-005` (**P1**), `V11-CLOUD-006` (P2), `V11-CLOUD-007` (P3), `V11-CLOUD-008` (P2) | **Revise `M8-B3B-008` & `M8-B3B-009`**; `M8-B3B-002` |
| 4 | `7428446028` | `CLOUD-W03-M10-TOPICS-02` | `c147dc6` | `accepted_with_modifications` | `V11-CLOUD-009`..`V11-CLOUD-018` (**4 P1, 6 P2**) | Cross-linked to `M8-B1B-017`, `M8-B2B-004/007/020` |
| 5 | `7428496667` | `CLOUD-M11-FIG-SPEC-01` | `c147dc6` | `accepted_with_modifications` | `0` (scope conflict resolved via `mission.md`) | `CLOUD-FIG-01` resolved against `mission.md` Sec. 8.6 & `M8-B3B-001` |
| 6 | `7428568933` | `CLOUD-M12-LAB-AUDIT-01` | `c147dc6` | `accepted_with_modifications` | `V11-CLOUD-019`..`V11-CLOUD-026` (**4 P1, 4 P2**) | Wave-3 `CLOUD-M12-LAB-EXEC-01` open |
| 7 | `7428624760` | `CLOUD-READONLY-APP-CHECK-01` | `c147dc6` | `accepted_with_modifications` | `V11-CLOUD-027`..`V11-CLOUD-031` (**1 P1, 4 P2**) | Confirms `M8-GESA-001/002`, `M8-B3B-007` (open P0); maps to `M8-B3B-008/009/014`, `M8-GESA-006` |

**Totals**: `31` net new deduplicated findings (`V11-CLOUD-001`..`V11-CLOUD-031`: `11 P1`, `19 P2`, `1 P3`), `0` new P0s (existing P0s `M8-B3B-007` and `M8-B3B-008` remain open, with `M8-B3B-008` requiring critical metadata revision rather than deletion), and `2` critical updates to `M8-B3B-008` and `M8-B3B-009`.

---

## 2. Empirical Verification of Critical Claims

### 2.1 `7428207157` (`CLOUD-W04-04` P1): `ch33` Standard-MPC `u_ss` Under `f_d = -40 N`

- **Textbook Claim** (`book/canonical/band3/ch33_mpc_kranregelung_c13.tex:212`):
  > *"woraus die kompensierende Haltekraft $u_{\mathrm{ss}} = -g m_l \swayalpha_{\mathrm{ss}} = -f_d = +40{,}0\,\unit{N}$ folgt! Ohne St\"ormodell setzt Standard-MPC $u_{\mathrm{ss}} = 0$, sodass die Last den Kran dauerhaft um $0{,}495\,\unit{m}$ vom Sollwert wegzieht."*
- **Independent Execution** (`argesim_benchmarks/solvers/control/crane_c13.py` via `python3 -B`):
  - `C13StandardMPC(horizon=25, f_max=160.0, du_max=40.0)` with `disturbance_fn = lambda t: -40.0 if t >= 8.0 else 0.0`, `t_end = 25.0`:
    - Terminal state: `x(25s) = [2.50459157, -1.327e-4, -0.04076752, 2.858e-6, 40.0159041]`
    - Terminal control force: **`u(25s) = +40.015612 N`** (NOT `0 N`!)
    - Steady-state trolley offset: `0.495408 m`
  - `C13OffsetFreeMPC(horizon=25, f_max=160.0, du_max=40.0)`:
    - Terminal state: `x(25s) = [2.99802699, -1.554e-5, -0.04075763, 8.432e-6, 40.0061218]`
    - Terminal control force: **`u(25s) = +40.004290 N`**, estimated disturbance `d_hat = -39.7845 N`, offset `0.001973 m`.
- **Adjudication**: **CONFIRMED GENUINE NEW P1 (`V11-CLOUD-003`)**. Not covered by any existing entry in `findings_db_v11.json` (`M8-B3B-006`, `M8-B3B-007`, `M8-GESA-010`). Under constant `f_d = -40 N`, static equilibrium physically requires `u_ss = -f_d = +40 N` regardless of controller (`u_ss = 0` would accelerate the trolley away without equilibrium). Standard-MPC sets the *nominal target reference* `u_ref = 0` (and `c_aff = 0`), forcing the closed-loop equilibrium to retain a `0.4954 m` tracking error so feedback supplies the required `+40 N`.

### 2.2 `7428281356` (`CLOUD-READONLY-BIB-NO-01`): Literature Integrity (`M8-B3B-008` & `M8-B3B-009`)

Independent web/arXiv verification confirms every key bibliographic correction in `7428281356`:
1. **`M8-B3B-008` (`zhou2026pcmno`, `arXiv:2611.19753`) -- DO NOT BLINDLY DELETE**:
   - `findings_db_v11.json` (`M8-B3B-008`) falsely labeled `arXiv:2611.19753` as "non-existent / hallucinated" and proposed deleting it.
   - **Verified Reality**: `arXiv:2611.19753` EXISTS: *"Learning Autoregressive Neural Operators on Solver-Defined Physical Constraint Manifolds"* by **Nannan Zhou, Guanmeng Xian, Ning Yang** (submitted 15 Nov 2026, accepted KDD 2027), proposing **PCM-NO** (solver-defined affine feasible sets, tangent projection, and metric retraction for autoregressive rollouts).
   - **Action**: Keep `M8-B3B-008` open as **P0 release blocker**, revise `bib_band3.bib:235-241` to the verified title/authors/preprint metadata, and audit `ch31_fehler_ood_uq_hybrid.tex:129` (was `:124` at `630c425`) so claims match PCM-NO's actual affine-feasible-set / retraction scope.
2. **`M8-B3B-009` (`rahman2024codano`, `shikhman2026ood`, `ma2024uqno`, and 7 sibling entries)**:
   - **`rahman2024codano`** (`bib_core.bib:481-487` & `appF:94`): Both `bib_core.bib:486` and `appF:94` cite **`arXiv:2403.03542`**, which is **DPOT** (*Auto-Regressive Denoising Operator Transformer for Large-Scale PDE Pre-Training*, Hao et al.), NOT CoDA-NO! Verified CoDA-NO ID is **`arXiv:2403.12553`** (NeurIPS 37, 2024, DOI `10.52202/079017-3306`, 12 authors). `M8-B3B-009` in `findings_db_v11.json` previously caught only the 8 omitted co-authors and missed this wrong arXiv ID!
   - **`shikhman2026ood`** (`bib_band3.bib:251-257` & `appF:95`): `M8-B3B-009` listed wrong ID `arXiv:2609.23529`. Verified correct ID is **`arXiv:2601.11428`** (Lennon J. Shikhman, *"Diagnosing Failure Modes of Neural Operators Across Diverse PDE Families"*, TMLR May 2026, OpenReview `0S1LWZHQYn`). Also resolve `appF:95` / `:103` published-vs-preprint contradiction.
   - **`ma2024uqno`** (`bib_band3.bib:177-183` & `appF:93`): **David Pitt** IS a co-author on the published TMLR 2024 paper (`bib_band3.bib:178` is correct to include Pitt; preliminary candidate discrepancy properly withdrawn).
   - **`barman2026hno`** (`arXiv:2611.13989`, Biswanath Barman, Rajendra K. Ray, *"Beyond Fourier and Laplace: The Hankel Neural Operator for Learning Solution Operators of Differential Equations"*), **`abid2026wlno`** (`arXiv:2605.24658`, Muhammad Abid, Arth Sojitra, Omer San), **`alvez2026fmno`** (`arXiv:2601.14810`, Anaclara Alvez-Canepa, Cyril Furtlehner, Francois Landes, *"Learning and extrapolating scale-invariant processes"*), **`qiu2026residual`** (`CMAME` 461 Part B, 119228, Yuan Qiu, Wolfgang Dahmen, Peng Chen), **`lan2026fluxnet`** (`ICML 2026`, PMLR 306:62530-62559), **`lu2025rno`** (`NeurIPS 38, 2025`), **`breitenecker1997c13`** (cite revised `SNE 16(1), Aug 2006, 27-29` by Schiftner, Breitenecker, Ecker for revised C13), **`berner2026funcspace`** (`Nat. Mach. Intell. 8:1173-1181` scope check at `ch29:125`): all verified.
3. **`ch30` & `operators.py` (`CLOUD-NO-01`..`06`)**:
   - **`V11-CLOUD-005` (P1, `CLOUD-NO-01`)**: Verified directly in `ch30:88` and `operators.py:378-383`: `w_theta = sin(theta) * Delta_theta` on equispaced interior points `np.linspace(0, pi, n_lat+2)[1:-1]` is labeled `"Clenshaw-Curtis"`, which is mathematically false (it is an equispaced midpoint/rectangle rule).
   - **`V11-CLOUD-008` (P2, `CLOUD-NO-06` + `CLOUD-APP-06`)**: Verified in `m4_sciml_operator_study.json`: printed break-even counts `334` (POD-Linear) and `4180` (ModalPhysicsOperator) ARE exact in the underlying JSON (`data_gen_wall_s = 0.043086 s` included in numerator, and per-seed ratio averaging `(4515.98 + 3843.81)/2 = 4179.90`), NOT errors; however, `ch30:265-269` and `appD:224` omit `data_gen_wall_s` and per-seed aggregation order, preventing reader verification (`63` and `3824` from printed means alone), and `appD:86` omits why RNO `421^2` is `"offen"` (accuracy/anchor gate `1/2`, not inference time).

### 2.3 `7428496667` (`CLOUD-M11-FIG-SPEC-01`): Authoritative 10 NO Families & 50 Legacy SVGs

- **NO Family-List Conflict (`CLOUD-FIG-01`)**:
  - `docs/quality/didactic_excellence/mission.md` Section 8.6 (lines 222-223), `book/canonical/band3/ch30_neural_operators.tex` (lines 17, 78-102), and `M8-B3B-001` define the **authoritative 10 Neural Operator families**:
    `FNO`, `TFNO`, `SFNO`, `UNO`, `UQNO`, `FNOGNO`, `GINO`, `LocalNO`, `CoDA-NO`, and `Physics-structured and modal operators`.
  - The Wave-2 offer text (`FNO, DeepONet, CNO, PINO, CoDA-NO, PCM-NO, MIONet, GNO/MGNO, SNO/WNO, Transolver/OFM`) was an unauthorized substitution error in the mailbox offer. Per `ORIGINAL_REQUEST.md` / `mission.md` primacy, `7428496667` **correctly refused the silent substitution** and produced specifications for the authoritative 10 families.
- **Verification**: Programmatic validation confirms all `10` figure specs contain the exact `12` required registry fields (`mission.md` Sec. 9.3), and the `50` legacy SVG paths match the `50` `recommended_action == "restore_redesign"` entries in `legacy_svg_audit.json` (`24 Tier A + 6 Tier B + 12 Tier C + 8 Tier D = 50`, 100% set equality).
- **Required Modifications for M11 Integration**: Align candidate black text `#000000` with `book/figures/style.py` `PALETTE["ink"] = "#1D3240"`, map `"stencil_diagram"` (`localno`) to the 15-category enum in `mission.md` Sec. 9.1 (or extend the enum explicitly), and update `related_equation` / `book_location` once M10 creates the dedicated subsections.

### 2.4 `7428446028` (`CLOUD-W03-M10-TOPICS-02`): `ch03/ch06/ch07/ch17/ch18` Spot-Checks

Every one of the `10` candidate findings (`4 P1 + 6 P2`) was verified verbatim against the `.tex` files at `c147dc6` (unchanged in `2a89180`):
- **`V11-CLOUD-009` (`T02-01`, P1, `ch17:88-124`)**: `ch17:95` claims `T_QSS = 4/a` even if `q` reaches inside `[-DeltaQ, +DeltaQ]` (holds only for symmetric `q = +-DeltaQ/2`; general `q_+ = r*DeltaQ` has `(1/a)(1/r + 1/(1-r)) >= 4/a`, and `q=0` stops); `ch17:88` introduces zero-cell nearest rounding before part (a)'s nonzero relay.
- **`V11-CLOUD-010` (`T02-02`, P1, `ch18:153-160`)**: `ch18:157` prints `210 Ereignisse je Sekunde!` for period `1/210 s` (2 events/cycle = **420 events/s**, contradicting `appE_band2_loesungen.tex:109`).
- **`V11-CLOUD-011` (`T02-03`, P1, `ch18:28-32` vs `166-170`)**: `ch18:167` uses `[95, 105)` with `q = 100`, contradicting `eq:II_8_cqss` (`[100, 110)` -> `q = 105`, immediately crossing to `[90, 100)` -> `q = 95`). Parallel to `M8-B2B-020` in `appE`.
- **`V11-CLOUD-012` (`T02-04`, P1, `ch06:203-204`)**: `ch06:203` claims cubic Hermite represents damped sinusoid `"exakt"`, contradicting `ch06:285`'s `O(h^4)` remainder.
- **`V11-CLOUD-013` (`T02-05`, P2, `ch06:193-194,354-368`)**: `ch06:193` calls order-5 LTE `"fuenfster Ordnung"` (`O(h^6)` leading LTE); `alg:I_6_adaptive_rk` omits `h_0` in inputs, `n_acc`/`n_rej` init and `n_acc` increment, and non-FSAL endpoint slope evaluation before logging `k_s`.
- **`V11-CLOUD-014` (`T02-06`, P2, `ch03:210-215`, `ch07:93`)**: Missing local Lipschitz `g'/J` (or `C^2`) and closeness hypotheses for quadratic Newton convergence (`x + |x|^(3/2)` counterexample gives order `1.5`).
- **`V11-CLOUD-015` (`T02-07`, P2, `ch07:270,287-291`)**: One-step `R(z)` L-stability vs multistep BDF2 companion matrix + variable-step zero-stability ratio limit (`r > 1 + sqrt(2)` amplifies `d_n`). Merged with `CLOUD-APP-04` (`appA:159`, `appE:297`).
- **`V11-CLOUD-016` (`T02-08`, P2, `ch18:66-81,128`)**: `p > 1` local derivative sign test vs physical equilibrium (`p=1`), `q^-` vs `2*DeltaQ` triangle bound, and `1.001*DeltaQ` error-bound propagation.
- **`V11-CLOUD-017` (`T02-09`, P2, `ch18:105`)**: `O(|due| * N)` per global event timestamp, not unconditional `O(N)`.
- **`V11-CLOUD-018` (`T02-10`, P2, `ch17:177-202`, `ch18:96-102`)**: Local scalar `h ~ DeltaQ^(1/p)` vs global `O(DeltaQ)` hypotheses; mLIQSS endpoint matching at `H` vs interior band extremum and bisection monotonicity.

### 2.5 `7428568933` (`CLOUD-M12-LAB-AUDIT-01`) & `7428624760` (`CLOUD-READONLY-APP-CHECK-01`)

- **Lab Counts & Contracts Verified**:
  - `20` labs, `733` `results/SHA256SUMS` entries, `7` `impl.cpp` labs (`core_bachelor`, `cp2_operatoren`, `kavitaet_verlauf`, `kavitaet_vollgitter`, `modaloperator`, `pdes_partitionierung`, `physik_residual`), `14/20` `tests/test_lab.py` files with only `test_model_and_config` and `test_sha256_manifest` (`47` total test methods across all 20 labs), and identical 8-key `lab_config.json` metadata schema across all 20 labs with zero physical/numerical parameters.
  - `labs/_shared/field_loader.py:194-199` (`V11-CLOUD-019` P1): `ARGESIM_FIELD_CACHE` cache hit bypasses archive identity, `verify=True`, SHA-256 check, and path confinement.
  - `labs/*/evaluate.py:29-53` (`V11-CLOUD-021` P1): Top-level `"status": "pass"` depends solely on `unittest.wasSuccessful()`, ignoring `checks["cpp20"]["status"] == "skipped"` or `missing_manifest` or zero tests.
  - `scripts/run_quality_gates.py:517` (`V11-CLOUD-025` P2): Invokes lab suites without `-I -B` or `env -u PYTHONPATH -u PYTHONHOME` (`mission.md` Sec. 11).
- **Appendices & Macros Verified**:
  - `142` unique `sol:` labels in `appE` (`40` Band I + `48` Band II + `54` Band III = `142`).
  - `M8-B3B-007` KKT **P0** defect confirmed still present in `appE_band3_loesungen.tex:219-225` (`u_0=0.5`, `u_1=-35/162=-0.216049 > -0.308087`, NOT "weiter nach negativ").
  - `M8-GESA-001` (`preamble.tex:107-173` catcode-11 vs catcode-12 `:`) and `M8-GESA-002` (`preamble.tex:286-498` tcolorbox counter/label scope) root causes confirmed.
  - Genuine new appendix findings: `V11-CLOUD-027` (P2, `appE_loesungen.tex` silent `IfFileExists` + missing 142-pair check), `V11-CLOUD-028` (**P1**, `appC:348-377` Gronwall missing continuity/AC and region containment), `V11-CLOUD-029` (P2, `appC:302-331` Sobolev trace proof gaps), `V11-CLOUD-030` (P2, `appA` unit/hypothesis precision), `V11-CLOUD-031` (P2, `appD:207-226` coverage metric & negative-result scoping).

---

## 3. Complete Deduplication Map (`cloud_candidate -> existing / new`)

| Cloud Candidate | Comment | Disposition | Target Finding ID | Cross-Links |
|---|---|---|---|---|
| `CLOUD-W03-PREC-01` | `7428131803` | Duplicate (add `ch05:511` note) | `V11-PR106-001` | `M8-B1A-017` |
| `CLOUD-W03-PREC-02` | `7428131803` | New (P2) | `V11-CLOUD-001` | `M8-B1A-012`, `M8-GESA-008` |
| `CLOUD-W03-PREC-03` | `7428131803` | New (P2) | `V11-CLOUD-002` | `M8-B3B-005`, `M8-GESA-010` |
| `CLOUD-W04-01` | `7428207157` | Duplicate | `M8-B1A-016` | -- |
| `CLOUD-W04-02` | `7428207157` | Duplicate | `M8-B1B-008` | `M8-B2A-004` |
| `CLOUD-W04-03` | `7428207157` | Duplicate (add `u_1 >= 0` bound note) | `M8-B3B-007` | -- |
| `CLOUD-W04-04` | `7428207157` | **New (P1)** | `V11-CLOUD-003` | `M8-GESA-010` |
| `CLOUD-W04-05` | `7428207157` | New (P2, narrowed to FISTA/Dykstra contract) | `V11-CLOUD-004` | `M8-B3B-006`, `M8-GESA-010` |
| `M8-B3B-008` | `7428281356` | **Revise existing P0 (do NOT delete)** | `M8-B3B-008` | `M8-B3B-009` |
| `M8-B3B-009` | `7428281356` | **Revise existing P1 (CoDA-NO/Shikhman IDs)** | `M8-B3B-009` | `M8-B3B-008` |
| `CLOUD-NO-01` | `7428281356` | **New (P1)** | `V11-CLOUD-005` | `M8-B3B-002` |
| `CLOUD-NO-02` | `7428281356` | Duplicate | `M8-B3B-002` | `M8-B3B-001` |
| `CLOUD-NO-03` | `7428281356` | Duplicate | `M8-B3B-002` | `M8-B3B-001` |
| `CLOUD-NO-04` | `7428281356` | New (P2) | `V11-CLOUD-006` | `M8-B3B-001` |
| `CLOUD-NO-05` | `7428281356` | New (P3) | `V11-CLOUD-007` | `M8-B3B-001`, `V11-CLOUD-026` |
| `CLOUD-NO-06` + `CLOUD-APP-06` | `7428281356` / `7428624760` | New (P2, merged) | `V11-CLOUD-008` | `M8-B3B-014` |
| `CLOUD-W03-T02-01` | `7428446028` | **New (P1)** | `V11-CLOUD-009` | `M8-B2B-001` |
| `CLOUD-W03-T02-02` | `7428446028` | **New (P1)** | `V11-CLOUD-010` | `M8-B2B-007` |
| `CLOUD-W03-T02-03` | `7428446028` | **New (P1)** | `V11-CLOUD-011` | `M8-B2B-020` |
| `CLOUD-W03-T02-04` | `7428446028` | **New (P1)** | `V11-CLOUD-012` | `M8-B1B-008` |
| `CLOUD-W03-T02-05` | `7428446028` | New (P2) | `V11-CLOUD-013` | `M8-B1B-017`, `M8-B1B-008` |
| `CLOUD-W03-T02-06` | `7428446028` | New (P2) | `V11-CLOUD-014` | `M8-B1A-009` |
| `CLOUD-W03-T02-07` + `CLOUD-APP-04` (BDF) | `7428446028` / `7428624760` | New (P2, merged) | `V11-CLOUD-015` | `M8-B1B-011` |
| `CLOUD-W03-T02-08` | `7428446028` | New (P2) | `V11-CLOUD-016` | `M8-B2B-007` |
| `CLOUD-W03-T02-09` | `7428446028` | New (P2) | `V11-CLOUD-017` | `M8-B2B-007` |
| `CLOUD-W03-T02-10` | `7428446028` | New (P2) | `V11-CLOUD-018` | `M8-B2B-004`, `M8-B2B-007` |
| `CLOUD-FIG-01` | `7428496667` | Governance conflict resolved | `null` (mailbox offer fix) | `M8-B3B-001` |
| `CLOUD-LAB-01` | `7428568933` | **New (P1)** | `V11-CLOUD-019` | -- |
| `CLOUD-LAB-02` | `7428568933` | **New (P1)** | `V11-CLOUD-020` | -- |
| `CLOUD-LAB-03` | `7428568933` | **New (P1)** | `V11-CLOUD-021` | -- |
| `CLOUD-LAB-04` | `7428568933` | New (P2) | `V11-CLOUD-022` | -- |
| `CLOUD-LAB-05` | `7428568933` | **New (P1)** | `V11-CLOUD-023` | -- |
| `CLOUD-LAB-06` | `7428568933` | New (P2) | `V11-CLOUD-024` | -- |
| `CLOUD-LAB-07` | `7428568933` | New (P2) | `V11-CLOUD-025` | -- |
| `CLOUD-LAB-08` | `7428568933` | New (P2) | `V11-CLOUD-026` | `V11-CLOUD-007` |
| `M8-GESA-001/002/B3B-007` | `7428624760` | Confirmed existing | `M8-GESA-001`, `M8-GESA-002`, `M8-B3B-007` | `M8-B3B-011` |
| `CLOUD-APP-01` | `7428624760` | New (P2) | `V11-CLOUD-027` | -- |
| `CLOUD-APP-02` | `7428624760` | **New (P1)** | `V11-CLOUD-028` | -- |
| `CLOUD-APP-03` | `7428624760` | New (P2) | `V11-CLOUD-029` | -- |
| `CLOUD-APP-04` | `7428624760` | New (P2) | `V11-CLOUD-030` | `M8-B1B-018`, `V11-PR106-001`, `V11-CLOUD-015` |
| `CLOUD-APP-05` | `7428624760` | New (P2) | `V11-CLOUD-031` | `M8-B3B-012` |
| `CLOUD-APP-07` | `7428624760` | Duplicate | `M8-B3B-009` | `M8-B3B-008` |
| `CLOUD-APP-08` | `7428624760` | Duplicate | `M8-B3B-014` | `M8-GESA-006`, `V11-CLOUD-019` |

---

## 4. Explicit Open Scope for Wave-3

1. **`CLOUD-M12-LAB-EXEC-01` (Runtime & Binary SHA-256 Verification)**:
   - Stream-verify actual SHA-256 digests of all `733` `SHA256SUMS` files and ~`251 MB` `Feldpakete.json` archives.
   - Read complete `labs/*/experiments/**` and `labs/*/reference/**` sources.
   - Execute all 20 labs via `env -u PYTHONPATH -u PYTHONHOME python3 -I -B evaluate.py` and verify the 7 `impl.cpp` builds in an isolated checkout.
   - Verify creation and 10-element completeness of the `18+` student mini-experiments (`labs/_mini_experiments/`).
2. **`CLOUD-APP-PAIRING-01` (Full 142-Exercise Pairing & XeLaTeX Verification)**:
   - Authorize `book/canonical/band1/ch01..ch10`, `band2/ch11..ch22`, `band3/ch23..ch34`, and `appB` to verify 1-to-1 pairwise correspondence between all `142` `\begin{aufgabe}` statements and all `142` `appE` `sol:` solutions.
   - Run minimal XeLaTeX regression fixture and 4-PDF visual/aux inspection (`band1`, `band2`, `band3`, `gesamtausgabe`) for `M8-GESA-001` and `M8-GESA-002`.
3. **`CLOUD-BIB-PRIMARY-CLOSURE-01` (Primary PDF Claim-to-Source Closure)**:
   - Verify `ch31:129` claim-to-source alignment against the full `arXiv:2611.19753` (`PCM-NO`) PDF and `ch29:125` attribution fix for `berner2026funcspace`.
   - Confirm `SNE 16(1)` (Aug 2006) end page (`29`) and final `TMLR` metadata for `kossaifi2024tfno`, `ma2024uqno`, and `shikhman2026ood`.
