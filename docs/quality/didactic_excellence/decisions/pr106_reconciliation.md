# PR #106 Reconciliation Plan (`origin/docs/band1-entry-revision`, `92256ae`)

- **Open PR**: `#106` (`https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/pull/106`)
- **Source Branch / Commit**: `origin/docs/band1-entry-revision` at `92256aef15b7c61366984834970d7fbbd776f316`
- **Base Commit**: `main` at `97a2016bbbf13f758e0ccdfeb949046bf82ff0ab` (`book-v10.0`)
- **Delta Size**: `20` files changed, `+3632 / -2047` lines

## 1. Scope of Valid Concurrent Work in PR #106

PR #106 revises the Band I entry sequence and related figures/artifacts:
- Canonical TeX:
  - `book/canonical/band1/00_frontmatter.tex`
  - `book/canonical/band1/ch01_motivation_modellierung.tex` (nonlinear pendulum $T(60^\circ)$ vs small-angle $T_0$, verification vs validation, measurement noise bound)
  - `book/canonical/band1/ch02_phaenomene_zu_modellen.tex`
  - `book/canonical/band1/ch05_ode_explizit.tex` (normalized phase-space Euler energy growth derivation, `tab:I_5_energie`, `fig_I_05b`)
  - `book/canonical/appendices/appE_band1_p1_loesungen.tex`
- Figures & Traceability:
  - `book/figures/band1/generate_band1_figures.py`
  - `book/figures/band1/fig_I_01_motivation_tank_pendulum.{pdf,svg}`
  - `book/figures/band1/fig_I_05b_euler_phase_energy.{pdf,svg}` (new)
  - `book/figures/band1/fig_I_08_dae_geometric.{pdf,svg}`
  - `book/figures/figure_registry.csv`, `book/figures/figure_registry_band1.csv`
  - `docs/quality/grand_revision/traceability/manifest_index.json`
  - `docs/quality/grand_revision/traceability/manifests/m5_fig_band1.json`
- Build Artifacts:
  - `docs/ARGESIM_Band_I_Grundlagen.pdf`, `docs/ARGESIM_SOLVER_STUDY.pdf`, `docs/ARGESIM_Bachelor_Rechenlabor.zip`, `docs/ARGESIM_Buchstand.json`

## 2. Known Unresolved Codex P2 Finding on `92256ae`

- **Location**: `book/canonical/band1/ch05_ode_explizit.tex` line `511` (`merksatz` box), plus related wording at line `258` and `fehlerquelle` line `506`.
- **Observed Text at `92256ae:511`**:
  *"Auf einem festen Zeitintervall $[0, T]$ konvergiert auch die Energie mit $\hstep \to 0$; f\"ur lange L\"aufe bei festem $\hstep > 0$ und f\"ur exakte Energieerhaltung braucht es dagegen h\"ohere oder symplektische Verfahren."*
- **Observed Text at `92256ae:258`**:
  *"Strukturelle Langzeit-Energieerhaltung verlangt geometrische bzw.\ symplektische Integratoren wie das St\"ormer--Verlet-Verfahren (\kapref{ch:I_8})."*
- **Mathematical Defect**:
  1. Symplectic integrators such as Stoermer-Verlet do **not** conserve the exact original Hamiltonian/energy $E$ at finite step size $\hstep > 0$ (indeed, line `302` of the same file empirically reports Stoermer-Verlet exhibiting bounded oscillatory energy deviation $1{,}00\cdot 10^{-2}$ without secular drift). Backward error analysis shows they conserve a nearby *modified Hamiltonian* $\tilde{H}_{\hstep}$, yielding bounded oscillatory energy error without secular drift (`beschr\"ankte, nicht-driftende Energieoszillation`).
  2. Higher-order non-symplectic methods (e.g., `rk4`) reduce the secular drift rate on fixed horizons, rather than achieving exact energy conservation on arbitrarily long horizons.

## 3. Mandatory Reconciliation Protocol (`WP-M8-03`, Pre-M9/M10 Band I Lock)

1. **Preserve All Valid Work**: Never overwrite PR #106 revisions in `ch01`, `ch02`, `ch05`, `appE_band1_p1_loesungen.tex`, or `fig_I_05b` from `97a2016`.
2. **Independent Audit & Repair on `v11/reconcile-pr106`**:
   - Branch `v11/reconcile-pr106` from `92256ae` (or merge `92256ae` cleanly into the `v11.0` integration line before any M9/M10 Band I edits).
   - Independently review `ch01`, `ch02`, `ch05` (`tab:I_5_energie`, `fig_I_05b`), `appE_band1_p1_loesungen.tex`, and `fig_I_08` via `W09` (`97a2016..92256ae`).
   - Repair `ch05_ode_explizit.tex` line `511` (and align lines `258` and `506`) to distinguish clearly between: (a) convergence on fixed $[0, T]$ as $\hstep \to 0$, (b) small secular drift of high-order non-symplectic methods (`rk4`), and (c) conservation of a modified Hamiltonian / bounded non-drifting energy oscillation (`beschr\"ankte, nicht-driftende Energieoszillation`) by symplectic methods such as Stoermer-Verlet.
   - Re-verify `fig_I_05b` provenance (`m5_fig_band1.json`, `figure_registry_band1.csv`) and regenerate affected PDFs/manifests if any `.tex`/`.py` changed.
3. **Controlled Integration**:
   - Only after independent Reviewer A + Reviewer C/B verification of the PR #106 reconciliation commit may `M9` (`WP-M9-02`) and `M10` (`WP-M10-01`) edit Band I canonical chapters.
   - Respect GitHub repository permissions when syncing PR #106 (update PR #106 if authorized, or maintain reconciled local `v11.0` integration branch if push permissions are absent).
