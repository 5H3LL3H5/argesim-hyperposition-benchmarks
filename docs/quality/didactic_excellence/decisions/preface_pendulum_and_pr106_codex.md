# Binding Directives: Preface Hook Replacement (`WP-M9-01B`) and PR #106 Codex Closure (`WP-M8-03B`)

- **Mission**: ARGESIM v11.0 (M8-M14) on branch `rev/m9-leitbeispiele`
- **Recorded**: 2026-12-04T23:18:00Z
- **Work Packages**: `WP-M8-03B` (Queue Position 1) and `WP-M9-01B` (Queue Position 3)

## 1. Binding Directives

### Directive A (`WP-M9-01B`, Finding `V11-PREF-001`)
Completely replace the Federwagen (`LB-01`) as the primary introductory hook in
`book/canonical/band1/00_frontmatter.tex` (line 11) with a rich, physical
pendulum / nonlinear entry hook aligned with the Band I entry sequence and
Leitbeispiele, while preserving the three guiding questions, Papula-inspired
didactic voice, and pure 7-bit ASCII LaTeX conventions.

### Directive B (`WP-M8-03B`, Finding `V11-PR106-001`)
Finish all applicable open Codex review findings on the repository, particularly
PR #106 review thread `PRRT_kwDOTi3Pns6_zzAh` in
`book/canonical/band1/ch05_ode_explizit.tex`, with rigorous mathematical wording,
independent Python verification, and automated numerical regression coverage
(`tests/test_pr106_codex_energy.py`).

## 2. Live GitHub Audit of Open PRs and Codex Review Threads

Live GitHub GraphQL and REST audit executed via `gh` against
`5H3LL3H5/argesim-hyperposition-benchmarks` on 2026-12-04 confirmed:

1. **Sole Open PR**: PR `#106`
   - URL: `https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/pull/106`
   - Title: `Einstieg in Band I (I.1, I.2, I.5) ueberarbeiten`
   - Branches: `docs/band1-entry-revision` -> `main`
   - Remote head commit: `92256aef15b7c61366984834970d7fbbd776f316`
2. **Sole Unresolved Review Thread**: `PRRT_kwDOTi3Pns6_zzAh`
   - `isResolved`: `false`
   - Path / Line on PR #106 head: `book/canonical/band1/ch05_ode_explizit.tex:511`
   - Review Comment ID: `4803101323` (`author: chatgpt-codex-connector`)
   - PR Summary Comment ID: `7418512503` (`author: chatgpt-codex-connector[bot]`,
     `has_any_findings: true`, `has_unresolved_findings: true`)

## 3. Independent Numerical Verification of the Codex Example

For the undamped harmonic oscillator (`tab:I_5_energie`, `ch05_ode_explizit.tex:263`)
with $m = 2\unit{kg}$, $k = 8\unit{N/m}$, $\omega = \sqrt{k/m} = 2\unit{rad/s}$,
$q_0 = 0.25\unit{m}$, $v_0 = 0\unit{m/s}$, and step size $h = 0.05\unit{s}$
(note: $q_0 = 0.25\unit{m}$ gives $E_0 = \frac{1}{2} k q_0^2 = 0.25\unit{J}$;
by contrast $q_0 = 0.5\unit{m}$ would give $E_0 = 1.0\unit{J}$):

- **Initial physical energy**:
  $$E_0 = \frac{1}{2} m v_0^2 + \frac{1}{2} k q_0^2 = \frac{1}{4}\unit{J} = 0.25\unit{J}.$$
- **One Stoermer-Verlet (velocity Verlet) step ($h = 0.05\unit{s}$, $h\omega = 0.1$)**:
  $$v_{1/2} = -0.05\unit{m/s}, \quad q_1 = 0.24875\unit{m}, \quad v_1 = -0.049875\unit{m/s},$$
  $$E_1 = \frac{15999601}{64000000}\unit{J} = 0.249993765625\unit{J} \neq E_0.$$
- **Exact quadratic modified-energy invariant for $0 < h\omega < 2$**:
  $$\tilde{H}_h(q, v) = \frac{m v^2}{2\bigl(1 - \frac{1}{4} h^2 \omega^2\bigr)} + \frac{1}{2} k q^2.$$
  For the linear harmonic oscillator with $0 < h\omega < 2$, $\tilde{H}_h(q_n, v_n) = \tilde{H}_h(q_0, v_0)$ holds identically at every step $n$, bounding the physical energy error as an $\mathcal{O}(h^2)$ oscillation without secular drift.
- **Nonlinear contrast**: For general nonlinear Hamiltonian systems, backward error analysis yields only a formal / truncated modified Hamiltonian approximately conserved over finite (for analytic systems, exponentially long) time horizons under smoothness/analyticity, sufficiently small fixed step size $h$, and compact phase-space regions.
- **Exact energy preservation**: Implicit midpoint preserves quadratic Hamiltonians/invariants (including the harmonic oscillator energy $H$) exactly for all $h > 0$; discrete-gradient / average-vector-field (AVF) / projection methods address exact energy preservation for general nonlinear Hamiltonians.

## 4. Open Gate Policy Under Resource Constraint (`ORANGE`/`RED`, `max_heavy_tasks == 0`)

Live `tools/review_workflows/resource_controller.py --status --json` reports
`max_heavy_tasks == 0` (`ORANGE`/`RED` due to low `MemAvailable`). Therefore:

1. **No heavy builds**: Docker XeLaTeX PDF rebuilds (`docs/ARGESIM_Band_I_Grundlagen.pdf`, `docs/ARGESIM_SOLVER_STUDY.pdf`, etc.) and heavy multi-process suites MUST NOT run while `max_heavy_tasks == 0`.
2. **Explicit open sub-gate**: `progress.json` retains
   `remote_pdf_rebuild_and_thread_resolution: "open_deferred_resource_orange"` on `WP-M8-03B`.
3. **Remote PR hygiene**:
   - NEVER push out-of-sync PDFs to `origin/docs/band1-entry-revision`.
   - NEVER resolve `PRRT_kwDOTi3Pns6_zzAh` prematurely.
   - Only after `max_heavy_tasks >= 1` allows rebuilding and verifying the affected PDFs cleanly from the tightened canonical TeX source may the reconciled branch/PDFs be synced and `PRRT_kwDOTi3Pns6_zzAh` resolved with full commit + PDF evidence.
