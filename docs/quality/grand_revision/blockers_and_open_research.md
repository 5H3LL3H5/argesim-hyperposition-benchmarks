# External Blockers & Open Research Register (`blockers_and_open_research.md`)

- **Project**: "Numerische Simulation dynamischer Systeme" (`ARGESIM Grand Revision v10.0`)
- **Branch**: `rev/m7-reviews-and-release`
- **Finding DB Reconciliation**: `224` `verified`, `1` `blocked` (`M6-BOOK-004`), `0` `open`, `0` `fixed`.

This register records only **genuine external data, toolchain, and hardware boundaries** plus **open scientific research questions** that cannot be resolved internally without external datasets or multi-hour dedicated compute. No repository defect is hidden behind this register.

---

## 1. Confirmed External & Environment Blockers

| ID | Category | Scope & Affected Artifacts | Root Cause (External) | Implemented Mitigation & Fallback |
|---|---|---|---|---|
| **`M6-BOOK-004`** | External Upstream Data Blocker (`status=blocked` in `findings_db.json`) | ARGESIM `C18` (Identification of Nonlinear Dynamics): `argesim_benchmarks/models/c18_nonlinear_identification.py`, `labs/fno_benchmarks/`, `ch29_sciml_grundlagen_c18.tex`, `appB`, `appD`, `appF` | Original 100 Hz experimental binary/CSV recordings from Belic et al. (`belic2002c18`) are absent from upstream ARGESIM benchmark archives. | `C18DataEvidence` (`c18_nonlinear_identification.py`, `labs/fno_benchmarks/results/daten/c18_figure_traces.csv`) preserves transparent provenance for the digitized Figure 1 PDF vector traces (`SHA-256 af31e3a2...`, `2,000` samples on `[0, 19.99] s`), dynamically reporting actual `sampling_hz=5.0` subsampling when evaluated in `sciml_operator_study.py`. `test_argesim_c18` and `test_argesim_c18_data` pass cleanly. |
| **EXT-ENV-CASADI** | Upstream Python 3.14 Binary Wheel Availability | Optional `[dae]` extra (`casadi>=3.6.7,<4`) in `pyproject.toml`, `argesim_benchmarks/solvers/dae.py:solve_dae`, `tests/test_dae.py` (`ResidualDAETests`) | No prebuilt `casadi` PyPI wheel exists for CPython `3.14.7` on the local Linux x86_64 host. | Core pure-Python stdlib symplectic Index-3 RATTLE (`rattle_circle_step`, `solve_rattle_pendulum` in `dae.py`) passes all verification tests on Python `>= 3.10` (`3.14.7` included). Optional `casadi`/IDAS parity checks are dispatched automatically to Python `3.12` via `ARGESIM_DAE_PYTHON` in `run_quality_gates.py --gate numerical` (`PR#99-5`) and skipped cleanly with explicit guard when `casadi` is absent. |
| **EXT-HW-GATE6** | Local Host Compute/Memory Ceiling (Gate 6: `extended_research`, `exit_code=3`) | Full `350,000`-step `257x257`/`421x421` CP2 QSS3/4 continuation sweeps, out-of-cache `n >= 512` LBM/PDES scaling, and large multi-seed Neural Operator hyperparameter sweeps (`.github/workflows/cp2-qss-langlauf.yml`) | Local laptop provides `2` physical cores / `4` SMT threads (`7.6 GiB` RAM); multi-hour sweeps exceed interactive single-session runtime budgets. | Per `ADR-005` and `SPEC.md`, Gate 6 (`extended_research`) is isolated behind `--run-extended`, cleanly returning `SKIPPED_EXTENDED` (`exit_code=3`) locally (`gates/extended_research_report.json`) while all `5` blocking gates (`fast`, `numerical`, `laboratory`, `scientific`, `publication`) execute and pass (`exit_code=0`) locally. |

---

## 2. Open Scientific Research Questions (Documented in Band III `ch34`)

1. **Parameter-Shift Out-of-Distribution Detection (`ch31`, `appD`)**:
   - Under spectral frequency shifts (`OOD HighFreq`), the spectral energy detector cleanly triggers `HybridCorrectedSolver` fallback (`ood_mean_alpha = 0.21424`, reducing error from `1.71-2.54` to `0.04064`).
   - Under diffusivity-parameter shift (`OOD Param`), pure spectral energy ratios do not detect the PDE operator coefficient mismatch, leaving `HybridCorrectedSolver` at `0.65851` vs. `0.653-0.718` for pure NOs. Designing physics-residual or PDE-parameter estimators for parameter-shift gating remains open research.
2. **Long-Horizon Autoregressive Rollout Stabilization & Operator MPC**:
   - Autoregressive 1-step `FNO1d` rollout over `30` steps still compounds error by `19.67x` (`0.2176 -> 4.2797 rel-L2`). Similarly, unguarded surrogate MPC (`Surrogate-Mismatch-NoFB`) drives `C13` crane sway to `2.163 rad` unless residual-guarded fallback restores nominal control (`0.2101 s` settling, `217` fallbacks). Provably stable learned operators without classical fallback remain open.
3. **Dynamic Load Balancing for Irregular Wavefront PDES (`CP1/C`, `C19R`)**:
   - Static partitioning under extreme wavefront concentration (`99.93%` activity on 1 of 4 LPs in `CP1/C`, `28.77M` discarded events vs. `4.66M` committed) defeats optimistic Time Warp speedup. Adaptive repartitioning and lookahead-aware LP migration remain open research topics.
4. **Full-Grid `C18` Free-Run Recurrent Neural Identification**:
   - At `25`-epoch CPU budgets on `5 Hz` subsampled digitized curves, linear ARX (`r = 0.94916`) and parallel residual ANN (`r = 0.95068`) outperform dynamic recurrent ANN (`r = 0.50680` one-step, `r = 0.57014` free-run). Obtaining the original `100 Hz` experimental data (`M6-BOOK-004`) would enable full-bandwidth free-run validation.
