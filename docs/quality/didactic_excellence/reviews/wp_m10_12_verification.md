# WP-M10-12 Independent Cold-Start Verification Report (Band I & Band II)

- **Verifier:** WP-M10-12-VERIFIER (Reviewers A + B + C + J)
- **Target Commits:**
  - Band I (`WP-M10-01`): `ea96129ba5f97a31a1835a66b2d7fe3c84ebff2e` (`band1/`, `appE_band1*`)
  - Band II (`WP-M10-02`): `bfd5b6ed5a8eeff9f97ead7efa20fab7287903ba` (`band2/`, `appE_band2*`)
  - DB Sync (`HEAD`): `732414d` (`docs/quality/didactic_excellence/findings/findings_db_v11.json`)
  - Shared Preamble Reference (`WP-M10-00-SYS`): `6a7a4a2bae41b8d79e5808893f0c398ca9550952`
- **Workspace Discipline:** Strictly read-only toward the entire repository (`book/`, `tests/`, `tools/`, `scripts/`, `docs/`, `argesim_benchmarks/`, `nsa_devs/`); zero Docker XeLaTeX builds or full `unittest discover` executed; no interference with concurrent `WP-M10-03` (`band3/`, `appC/`, `appD/`, `appE_band3*`, `operators/`).
- **Verdict:** `CHANGES_REQUESTED` (2 concrete Band I source defects in `ch01:298`/`ch09:103` and `ch10:165`, plus 1 supplemental precision/test gap in `ch05:335` & `tests/test_pr106_codex_energy.py`; all other 59/61 `awaiting_verification` findings and 21/21 Wave-3 `PAIR-I-01..10` & `PAIR-II-01..11` fixes verified; final PDF typography gate `W08` explicitly deferred/open until M13 rebuild).

---

## 1. Summary of Verdict & Actionable Defects

All 29 Band I and 32 Band II `awaiting_verification` findings in `findings_db_v11.json` (total 61) and all 21 Wave-3 semantic-pairing items (`PAIR-I-01..10`, `PAIR-II-01..11`) were audited against `ea96129`, `bfd5b6e`, the updated `.tex` files at `HEAD`, and live Python/repository checks.

Two concrete source defects and one supplemental `ch05` precision/test gap require surgical follow-through before closing M10 / rebuilding PDFs in M13:

1. **[P2 - Language/Babel Corruption] Straight ASCII quotes inside `\texttt{...}` in Band I (`ch01:298`, `ch09:103`):**
   - `book/canonical/band1/ch01_motivation_modellierung.tex:298`: `\texttt{"euler"}`, `\texttt{"rk4"}`, `\texttt{"rk45"}`. Because `book/canonical/preamble.tex` loads `\usepackage[ngerman]{babel}` without disabling active double-quote shorthands inside `\texttt`, `"e` renders as `e`-diaeresis (`\texttt{"euler"}` renders `"e` as `[e-diaeresis]uler"` in XeLaTeX) in XeLaTeX -- the exact same bug class fixed across Band II under `M8-B2A-011`.
   - `book/canonical/band1/ch09_hybride_systeme.tex:103`: `\texttt{EventBracket(..., diagnosis="time\_resolution")}` also uses straight `"` inside `\texttt{...}`.
   - **Required fix:** Replace straight `"` inside `\texttt{...}` with `\textquotedbl{}` at `ch01:298` and `ch09:103` (matching Band II convention).
2. **[P2 - Mathematical Sign Slip] Off-diagonal FEM element integral sign in `ea96129` (`ch10:165`):**
   - `book/canonical/band1/ch10_pde_mol_auswahl.tex:165` (added in `ea96129` for `M8-B1B-014`) states: `sowie $\int_0^1 (\mp 1/\ell)(\pm 1/\ell)\ell\dd s = \mp 1/\ell$`.
   - For the two hat functions $\phi_1'(x) = -1/\ell$ and $\phi_2'(x) = +1/\ell$, the product $(\mp 1/\ell)(\pm 1/\ell)$ is always negative ($-1/\ell^2$), so the off-diagonal integral equals $-1/\ell$ (for both sign choices), not $\mp 1/\ell$; meanwhile the diagonal integral $(\mp 1/\ell)^2 \ell$ equals $+1/\ell$.
   - **Required fix:** Write the diagonal and off-diagonal integrals explicitly as `$\int_0^1 (\mp 1/\ell)^2 \ell\,\mathrm{d}s = 1/\ell$ und $\int_0^1 (-1/\ell)(+1/\ell)\ell\,\mathrm{d}s = -1/\ell$`.
3. **[P2 - Supplemental Precision & Analytical Test Gap] `ch05:335` (`V11-PR106-001` / `CLOUD-W03-PREC-01`, Issue #107 `7429710414` / `7429720132`):**
   - **Already resolved in `ea96129`:** `ch05:310` (`tab:I_5_energie` note) already resolves `CLOUD-W04-01` / `M8-B1A-016` (independently verified with `explicit.py:euler(step=0.01)` on `[0, 10]`: `accepted_steps = 1001`, `t_prev = 9.9999999999998312`, `last_dt = 1.688e-13 s`); `ch05:258-287,335` already cover `V11-PR106-001` / `CLOUD-W03-PREC-01` (`(1+s^2)` Euler multiplier, modified invariant on `0 < s < 2`, `E_1 = 0.249993765625 J`, and exact-ODE-invariant qualification).
   - **Open precision point at `ch05:335` (old line `302`):** `ch05:335` still states `"eine beschr\"ankte oszillierende Energieabweichung von 1{,}00\cdot 10^{-2}"` for `m=k=q_0=1, v_0=0, h=0.2, n=500` without stating the exact closed-form `(E_n - E_0)/E_0 = -(s^2/4)\sin^2(2n\arcsin(s/2))` (verified to `3.105e-15`) or explicitly distinguishing the theoretical bound (`s^2/4 = 0,01`), observed maximum over `n=1..500` (`0,00999982`), and signed terminal error at `n=500` (`-0,00126443`; Euler `1.04^500 - 1 = 3.286016e8`).
   - **Analytical regression test gap in `tests/test_pr106_codex_energy.py`:** The file tests `E_1`, the modified Hamiltonian, `O(h^2)` scaling, `implicit_midpoint`, and `rk4` secular drift, but does not yet assert: (a) the closed-form `(E_n - E_0)/E_0 = -(s^2/4)\sin^2(2n\arcsin(s/2))` / bound `0.01` / observed max `0.00999982` / terminal `-0.00126443`, (b) critical `s = h*omega = 2` boundary degeneration (e.g., `(q_0, v_0)=(0, 1)` gives `q_n = (-1)^{n+1}*2n`, quadratic `E_n` growth), or (c) `explicit.py:euler(h=0.01, T=10.0)` `1001`-step terminal micro-step (`last_dt ~ 1.69e-13 s`).
   - **Required fix:** Refine `ch05:335` prose with the closed-form expression and bound/observed-max/terminal distinction, and add the three analytical assertions to `tests/test_pr106_codex_energy.py` in the post-review W07 surgical commit.

### Non-Blocking Polish Notes (Informational)
- `book/canonical/band2/ch18_liqss_stiff_qss.tex:296`: The `liqss_bdf` C01 benchmark count (`540` accepted steps, `23,218` RHS evals, max error `1.927e-2`) is reproduced exactly by `solve_ivp(..., "liqss_bdf", options={"quantum": (0.05, 0.005, 0.0005), "bdf_partition": (2,), "rtol": 1e-4, "atol": 1e-6})`, whereas default `(rtol=1e-6, atol=1e-9)` yields `5143` steps / `204,021` RHS evals. Mentioning `(rtol=1e-4, atol=1e-6)` explicitly in `ch18:296` improves reproducibility.
- `ch11:215`, `ch14:282`, `ch16:223`: Three Band II listing captions still contain ASCII umlaut transliterations (`Pruefung`, `Reversibilitaet`, `Aufloesung`), whereas Band I listing captions (`M8-B1A-003`) are 100% clean.
- **Open PDF Gate (`W08`):** Visual PDF verification of `preamble.tex` fixes (`\kapref`, `\volref`, `tcolorbox` counter/label alignment, `ch18` short header collision, blank verso headers, `tabularx` wrapping) remains explicitly deferred/open until the M13 Docker XeLaTeX rebuild.

---

## 2. Verification of the 61 `awaiting_verification` Findings

### 2.1 Band I (`29` findings, `ea96129` + prior integrated commits)

| ID | Sev | Target | Status | Key Evidence |
| :--- | :--- | :--- | :--- | :--- |
| `M8-B1A-002` | P1 | `band1/00_frontmatter.tex:73-89` | VERIFIED | `tab:band1_leitbeispiele` anchors aligned with ch01..ch10 (incl. LB-05 in ch02/04/08/09). |
| `M8-B1A-003` | P1 | `band1/00_frontmatter.tex` + captions | PARTIAL | Band I listing captions fixed (`ch01`, `ch02`, `ch03`, `ch05`); `preamble.tex` fixed in `6a7a4a2`; **`ch01:298` / `ch09:103` `\texttt{"..."}` babel shorthand defect**; PDF `W08` deferred to M13. |
| `M8-B1A-004` | P1 | `ch01:74-128,391` | VERIFIED | `T=4*T_quarter` symmetry, half-angle substitution & `cos(psi)` cancellation, Taylor+calculus sensor `h_opt`, heater `z = theta - 40` shift displayed. |
| `M8-B1A-007` | P1 | `ch02:142-275` | VERIFIED | Pendulum `J = m*l^2` and `-mg sin(phi)`, 2-block `a=1/480, b=1/30` + Kalman `O`, tank partial fractions, `\partial\statevec{F}/\partial\tdot{\statevec{y}}` legible subscript. |
| `M8-B1A-008` | P1 | `ch02:154-204`, `ch04:188-228` | VERIFIED | Substantive LB-05 (`c13_crane.py`) Euler-Lagrange, state-space, linearization, eigenfrequency derivations and probe (`< 1e-13`). |
| `M8-B1A-009` | P1 | `ch03:60-340` | VERIFIED | Geometric tangent projection, full 2x2 & 3x2 SVD + `||K^-1||_2=1/sigma_min(K)`, polynomial division `p=wq+r`, Peano integration by parts + `|q''(s)|<=2` + Liouville contradiction, `C_c^infty` weak derivative, regression separated (`subsubsec:I_3_kleinste_quadrate`). |
| `M8-B1A-011` | P2 | `ch03:300` | VERIFIED | `125/768 = 0,162760 ml` and `1000 ml * G(1) = 746,8241328124 ml` exact. |
| `M8-B1A-012` | P1 | `ch04:116-186` | VERIFIED | `(lambda+1)^3=0` cascade, `d/dt(e^{tA})=Ae^{tA}`, defective Jordan blocks, complex spirals, Lyapunov/LaSalle, damped pendulum `T` and `e^{-gamma T}`. |
| `M8-B1A-014` | P1 | `ch05:60-420` | VERIFIED | 2-stage geometry & order conditions before Butcher tableau, Euler/Midpoint/Heun tableaux, 8 order-4 conditions verified on RK4, Kutta3 `\frac{1}{6}(1,4,1)^T`, Airy quotient rule + `W,D` + `2a_7, 42a_7` bounds. |
| `M8-B1A-016` | P2 | `ch05:305` | VERIFIED | `euler (h=0.01)` `1001` steps explained via binary64 `t_1000 ~ 9.999999999999831 s` and `1.69e-13 s` remainder step. |
| `M8-B1A-017` | P2 | `ch05:302-306` | VERIFIED | Stoermer-Verlet row (`h=0.05 s`) added on LB-01 (`m=2, k=8, q0=0.25, v0=0`), `0.2494836313`, `0.2494752259`, band `[0.249375, 0.250000]`. |
| `M8-B1A-018` | P2 | `appE_band1_p1:112,340` | VERIFIED | Explicit units in `sol:I_2_2`, discrete `N=401` vs `N=402` verification in `sol:I_5_2`. |
| `M8-B1B-001` | P1 | `ch08:158-198` | VERIFIED | Full `subsec:I_8_c13_dae` (Cartesian 8-var rope DAE, index 3->2->1, `lambda` formula, probe `118.1898 N/m`). |
| `M8-B1B-002` | P1 | `ch09:49-60` | VERIFIED | 3-mode LB-05 hybrid automaton (`normal`, `brake_active`, `emergency_stop`), guards/resets, `0.1 s` ZOH. |
| `M8-B1B-008` | P1 | `ch06:33-245` | VERIFIED | Progressive RK narrative, DP5(4) 7-stage FSAL rationale, PI `k_I/k_P` & `E_alt=1`, Hermite `p(1/2)=0.81813333` check. |
| `M8-B1B-009` | P1 | `ch06:385-430` | VERIFIED | `hermite_midpoint` added to Listing 6.1; Laborbox table explicitly distinguishes `rk_adaptiv.py (PI)` (`38/2`) from `argesim_benchmarks (I)` (`31/2`). |
| `M8-B1B-010` | P1 | `ch07:241-258` | VERIFIED | Full ESDIRK 3/2a tableau (`eq:I_7_esdirk32_tableau`) matches `embedded23.py` and `alg:I_7_esdirk`. |
| `M8-B1B-011` | P2 | `ch07:175-433` | VERIFIED | 3x self-substitution + telescoping check, `-6*kappa/z^4` factoring, Lagrange derivation of `eq:I_7_var_bdf2`, root locus & BDF7 loss, `'vier' -> 'sechs'`. |
| `M8-B1B-012` | P1 | `ch08:116-247` | VERIFIED | General holonomic RATTLE derived + time-reversibility proved + specialized to circle, Pantelides graph explained before `err:I_8_pantelides`, MVT step for `psi(s)=(1-s)^{-1/2}`. |
| `M8-B1B-013` | P1 | `ch09:91-155` | VERIFIED | Explicit IQI/secant/fallback rules for Brent-Dekker, `(1+h/4)` Hermite perturbation derived, `O(||delta x^-||^2)` + `eq:I_9_hybrid_chain`. |
| `M8-B1B-014` | P1 | `ch10:80-215` | PARTIAL | Parabolic `r` vs hyperbolic `CFL` separated in text & `fig:I_10`, `rho A u` units defined, Upwind/LW modified PDE, Thom wall derived, paradigms expanded; **sign typo `(\mp 1/\ell)(\pm 1/\ell)\ell\dd s = \mp 1/\ell` at `ch10:165`**. |
| `M8-B1B-015` | P1 | `ch06` + `preamble.tex` | VERIFIED (W08 open) | Redundant `im Band II` removed at `ch06`; `preamble.tex` fixed in `6a7a4a2`; PDF `W08` deferred to M13. |
| `M8-B1B-017` | P2 | `ch06:176,193`, `ch10:228` | VERIFIED | `vielfach bew\"ahrte siebenstufige`, `f\"unfter`, `\texttt{BDF1}--\texttt{BDF5}`. |
| `M8-B1B-019` | P3 | `appE_band1:87,137,298` | VERIFIED | `sol:I_6_4` factoring expanded, `sol:I_7_4` nodal error theorem stated, `sol:I_10_4` `rtol << dx^2` quantified. |
| `V11-CLOUD-001` | P2 | `ch04:198` | VERIFIED | Exact `tan(alpha_ss) = f_d/(m_l*g)` on `(-pi/2, pi/2)` + small-angle scope. |
| `V11-CLOUD-012` | P1 | `ch06:200` | VERIFIED | `exakt abbildet` replaced with `O(h^4)` Hermite accuracy (exact for polynomials degree <= 3). |
| `V11-CLOUD-013` | P2 | `ch06:191,355-368` | VERIFIED | `O(h^6)` vs `O(h^5)` distinguished; `alg:I_6_adaptive_rk` declares `h_0`, initializes `n_acc, n_rej`, increments `n_acc`, handles `k_end` for FSAL/non-FSAL. |
| `V11-CLOUD-014` | P2 | `ch03:239`, `ch07:93` | VERIFIED | Local Lipschitz `g'/J`, closeness, exact linear solve hypotheses + `g(s)=s+|s|^{3/2}` counterexample. |
| `V11-CLOUD-015` | P2 | `ch07:273-315` | VERIFIED | Companion-matrix stiff decay defined; variable-step BDF2 zero-stability bound `r < 1 + sqrt(2)` stated. |

### 2.2 Band II (`32` findings, `bfd5b6e` + prior integrated commits)

| ID | Sev | Target | Status | Key Evidence |
| :--- | :--- | :--- | :--- | :--- |
| `M8-B2A-001` | P1 | `band2/00_frontmatter.tex:67`, `ch11`, `ch14`, `ch15` | VERIFIED | LB-05/C13 integrated in `ch11` (`subsec:II_1_c13_rhs`), `ch14` (`subsec:II_4_c13_dae`), `ch15` (`subsec:II_5_c13_ereignisse`, `alg:II_5_c13_zoh`), `ch17` (`subsec:II_7_c13_qss_vergleich`). |
| `M8-B2A-002` | P1 | `band2/00_frontmatter.tex:63-66`, `ch11..ch14` | VERIFIED | LB-01 parameters aligned in `ch11:135` & `ch12:184`; C21 3-case-study disambiguation + RLC diode in `ch13:213-220`, `ch14:65`; C07 pin contact in `ch14:150`, `ch15:146`. |
| `M8-B2A-003` | P1 | `ch16:40-95` | VERIFIED | Atomic Parallel DEVS 8-tuple, Coupled Parallel DEVS 7-tuple (no Select), `S` vs `Q`, `X^b/Y^b`, explicit closure proof citing `def:II_6_atomic_devs`. |
| `M8-B2A-004` | P1 | `ch12:36-245` | VERIFIED | Full `BS3(2)` & `DP5(4)` tableaus (`eq:II_2_tableau_bs32`, `eq:II_2_tableau_dp54`), `(t_end-t_0)/100` heuristic, `1/q` with `q=min(p,p_hat)+1`, I-controller (`explicit.py`) vs PI (`rk_adaptiv.py`), 4th-order DP5(4) dense output. |
| `M8-B2A-005` | P1 | `ch13:25-240` | VERIFIED | Full ESDIRK 3/2a & Radau IIA tableaus, `c_3=c_4=1` & `q=3`, `alg:II_3_esdirk` aligned with `embedded23.py`, Schur block-diag, BDF1-5 `r<1+sqrt(2)`, `alg:II_3_coloring_banded`, `alg:II_3_jfnk`. |
| `M8-B2A-006` | P1 | `ch14:35-270` | VERIFIED | `F_{\dot{z}}=0` explicit, `solve_dae` pre-check vs `IDACalcIC`, BDF predictor/history in `alg:II_4_dae_init`, general holonomic RATTLE derived before circle specialization, `lambda` vs `tilde_lambda=lambda/m` harmonized across `ch11`/`ch14`/`appE_band2_p1`. |
| `M8-B2A-007` | P1 | `ch15:150-305` | VERIFIED | `alg:II_5_brent_ulp` matches `roots.py:130-152`; `alg:II_5_simulate_hybrid` matches `hybrid.py:155-265`; `subsec:II_5_saltation` worked; `0.00073575` documented in Listing 5.1. |
| `M8-B2A-011` | P1 | `band2/*.tex`, `appE_band2*.tex` | VERIFIED | Zero straight `"` inside `\texttt{...}` across all Band II and Appendix E Band II files (`\textquotedbl{}` applied consistently). |
| `M8-B2A-012` | P2 | `band2/00_frontmatter.tex:88-92` | VERIFIED (W08 open) | Raw `\texttt{...}` removed at line 92; `preamble.tex` fixed in `6a7a4a2`; PDF `W08` deferred to M13. |
| `M8-B2A-013` | P2 | `ch16:145,202-206` | VERIFIED | `run_relay_chain` / `ProcessedEvent` / `input_delay_microsteps` / `RelayResult.checksum` explained; `alg:II_6_scheduler` Phase 1 & 2 EIC/EOC/IC bag routing added. |
| `M8-B2A-014` | P2 | `band2/ch11..ch16` | VERIFIED | Zero `(Niveau` rubric tags across all Band I & Band II `.tex` files. |
| `M8-B2A-015` | P2 | `ch12:300-325`, `ch13:322-352`, `ch15:415` | VERIFIED | Repo-relative paths and exact `(atol, rtol, h_0)` parameters added in `tab:II_2_experiment`, `tab:II_3_experiment`, `radau_iia.py`, `ball.py`. |
| `M8-B2A-017` | P2 | `ch11:160-173` | VERIFIED | Leibniz alternating-series bound for `lambda=-2 < 0`, `0 < 2h <= 6`, Lagrange remainder, `32*eps_mach` allowance justified. |
| `M8-B2B-001` | P1 | `ch17` (`bsp:II_7_coupled_qss1_calendar`) | VERIFIED | 6-step hand-worked coupled 2-state QSS1 example with active + stale calendar entries, verified against `qss1`. |
| `M8-B2B-002` | P1 | `ch17:433-489` | VERIFIED | LB-01 counts (`388, 51, 22`) and `subsec:II_7_c13_qss_vergleich` for LB-05/C13 added and verified. |
| `M8-B2B-004` | P1 | `ch17:236-260` | VERIFIED | Exact Sturm chain (`_certified_roots`), `_CENTRED_TAYLOR_STENCILS` weights for QSS3/4, `_bootstrap_explicit_polynomials`, nonlinear `dx=-x^2` QSS3 hand check. |
| `M8-B2B-005` | P2 | `ch17:345-380` | VERIFIED | Listing 7.1 now includes coupled 3-state decay+oscillator `InitialValueProblem` matching prose. |
| `M8-B2B-007` | P1 | `ch18:64-205` | VERIFIED | `eq:II_8_dfut` & `eq:II_8_liqss_poly` derived, `eq:II_8_mliqss1_system` + 72-step H-bisection documented, eLIQSS/CheQSS `H` formula derived, `bsp:II_8_mliqss_liqss2_hand` worked for LIQSS2 & mLIQSS1. |
| `M8-B2B-008` | P1 | `ch18:7` | VERIFIED (W08 open) | Short chapter title `[Steife und spezialisierte QSS-Varianten]` added; PDF `W08` deferred to M13. |
| `M8-B2B-009` | P1 | `ch18:296-297` | VERIFIED | Substantive C01 (`liqss1/2`, `mliqss1`, `liqss_bdf`) and C21 (`149` events) benchmarks added and verified. |
| `M8-B2B-012` | P2 | `ch19:86-188` | VERIFIED | `alg:II_9_calendar_resize`, `alg:II_9_ladder_rung`, and LadderQueue rung-splitting trace added and verified against `nsa_devs/calendars.py`. |
| `M8-B2B-013` | P2 | `ch19:130,275` | VERIFIED | `floor((1-1)/2) = 0` fixed; LB-09 (`c22_queuing_policies.py`, `c20_complex_production.py`, C02) benchmark section added. |
| `M8-B2B-015` | P2 | `ch20:67-140,268` | VERIFIED | Integral Taylor remainder, `z(t)` & `eta_y(t)` defined in `eq:II_10_local_rollback`, Lagrange derivation of `eq:II_10_lagrange_bands`, C19R physical setup explained. |
| `M8-B2B-017` | P2 | `ch21:218-295` | VERIFIED (W08 open) | `O(eps^1)` continuity & Euler momentum equations shown in Chapman-Enskog, Zou-He x-momentum solve explicit, `preamble.tex` fixed in `6a7a4a2`. |
| `M8-B2B-018` | P1 | `ch22:163-205` | VERIFIED | `alg:II_12_scaling_metrics` matches `argesim_benchmarks/parallel.py:132-187` 100% (`*, scaling_type, topology`, `0.0` handling, `ScalingMetrics`). |
| `M8-B2B-020` | P2 | `appE_band2:131` | VERIFIED (W08 open) | Erroneous `unterer Rand q_0 = 45` removed in `sol:II_8_2`; strict `[45, 50)` midpoint `47.5` retained; `preamble.tex` fixed in `6a7a4a2`. |
| `V11-CLOUD-009` | P1 | `ch17:88-126` | VERIFIED | `satz:II_7_hysterese_4a` restricts `4/a` to `r=1/2`, derives `1/(a*r*(1-r)) >= 4/a`, notes `q=0` rest, distinguishes Mid-Tread vs Mid-Rise. |
| `V11-CLOUD-010` | P1 | `ch18:10,167` | VERIFIED | `210 Zyklen pro Sekunde, also 420 Quantisierungsereignisse je Sekunde` fixed in both Leitfrage and `bsp:II_8_stiff_hand`. |
| `V11-CLOUD-011` | P1 | `ch18:179` | VERIFIED | `bsp:II_8_rules` aligned with `eq:II_8_cqss` (`[100,110)` -> immediate crossing at `0^+` into `[90,100)`, `q=95`, `t_1=10/95`), verified against `cqss1`. |
| `V11-CLOUD-016` | P2 | `ch18:72-82,144` | VERIFIED | `p=1` equilibrium vs `p>1` frozen polynomial derivative sign test separated; `<= 2*DeltaQ_i` triangle bound & `1.001*DeltaQ_i` guard noted. |
| `V11-CLOUD-017` | P2 | `ch18:115` | VERIFIED | Complexity qualified as `O(|due|*N)` per global event timestamp (`O(N)` per due component, `O(1)` with sparse adjacency). |
| `V11-CLOUD-018` | P2 | `ch17:205`, `ch18:109` | VERIFIED | 4 global QSSp hypotheses stated; `p=1` monotonicity vs `p>=2` interior threshold guard & 72-step bisection fallback documented. |

---

## 3. Verification of Wave-3 Semantic Pairs (`21 / 21`)

- **Band I (`PAIR-I-01..10` from `7429345682.md`):**
  - `PAIR-I-01` (`ex:I_1_1` / `sol:I_1_1`): Verified `30*exp(-500) = 2.13737e-216 K`, `y_1^falsch = -14970 K`, relative total error `823.7119 = 82,371.19%`, correct Euler error `0.17563936 = 17.56%`.
  - `PAIR-I-02` (`sol:I_1_3`, `sol:I_1_4`): Identity map counterexample (energy invariant necessary, not sufficient) and C01 stability/basin/horizon + controlled step refinement added.
  - `PAIR-I-03` (`ex:I_2_4`, `sol:I_2_4`): Explicitly labels stationary sweep `P=10^4` as Task C diagnostic on Task B's loss grid (official Task B uses `P=0`).
  - `PAIR-I-04` (`ex:I_3_4`, `sol:I_3_4`): Derives `u(|f(x+h)|+|f(x-h)|)/(2h) <= u*M_0/h`, explicitly gives `f(t)=t` at `x=0` counterexample, states global `M_3=1` (`h_opt = 6.5442e-6`) and local `M_3=|cos(1)|` (`h_opt = 8.0349e-6`), and notes omitted subtraction/division rounding `O(u|f'(x)|)`.
  - `PAIR-I-05` (`sol:I_5_4`): Qualifies `N*eps` as heuristic order-of-magnitude estimate under bounded amplification (no strict worst-case guarantee).
  - `PAIR-I-06` (`appE_band1_loesungen.tex:60`): Exact rational arithmetic `R3(-0.5) = 29/48`, `R2(-0.5) = 463/768`, `delta_1 = 1/768`, `y2^[3] = 841/2304 = 0.36501736`, error `0.00286208`, improvement factor `12.07028` (explaining non-asymptotic regime at `z=-1`).
  - `PAIR-I-07` (`ch07:315`, `ex:I_7_3`, `sol:I_7_3`): Derives general `v_1 - v_1^* = (alpha_2/alpha_0)J = r^2/(1+2r)*J`; verifies `r=1 -> 1.1666667`, `r=0.5 -> 0.4375`, `r=2 -> 2.8`, `v_1 = 1.0095 m/s`; states fixed-`r` scaling explicitly.
  - `PAIR-I-08` (`sol:I_7_4`): Clarifies endpoint quadrature exactness for pure time-dependent polynomials `q(t)` of degree `<= 4` (not arbitrary state-dependent ODEs), separating stage order `3` (`O(h^4)`) from endpoint order `5`.
  - `PAIR-I-09` (`ex:I_8_3`, `sol:I_8_3`): Uses dimensionless `z = h|v|/ell` and states `(1,0)^T` / `(0,1)^T` initial-pose assumption for `(0,1)^T` tangency.
  - `PAIR-I-10` (`sol:I_10_4`): Clarifies stiffness relative to horizon/budget, allows both L-stable implicit RK and stiff BDF, and specifies fixed-grid temporal reference for event-splitting.

- **Band II (`PAIR-II-01..11` from `7429385236.md`):**
  - `PAIR-II-01` (`ch11`, `ex:II_1_3`, `sol:II_1_3`): `std::span<const double>` and `AllocGuard` caveats match `rhs_vertrag.cpp:26-106`; `lambda_dot = 0` vs smooth trajectory `lambda_dot = -3g*v_y/L^2 = -21.1896 s^-3` explicitly distinguished.
  - `PAIR-II-02` (`ex:II_1_4`, `sol:II_1_4`): Rejects naive `(t, state)` hook and post-hoc RHS re-evaluation; specifies immutable `AcceptedStepRecord(t_prev, t_curr, y_curr, rhs_curr, err_est, h)` cleanly separated from read-only attempt tracing.
  - `PAIR-II-03` (`sol:II_2_1`): Explicitly scopes `289` vs `336` FSAL count (no initial step probes, restarts, or extra endpoint evals).
  - `PAIR-II-04` (`ex:II_2_3`, `sol:II_2_3`): Natural `[-11/64, 13/64]` and Horner `[-9/64, 7/64]` interval enclosures on `[1/8, 3/8]` added alongside endpoints `5/64`, `-3/64` and derivative `[-3/4, -1/4]`.
  - `PAIR-II-05` (`sol:II_3_1`): Notes `|G(Y_0)| = 1` makes relative and absolute residuals numerically identical, distinct from scaled Newton correction.
  - `PAIR-II-06` (`sol:II_3_2`): Restricts `J/3` to `r=1` and states general `r^2/(1+2r)*J`.
  - `PAIR-II-07` (`ex:II_3_3`, `sol:II_3_3`): Assumes non-periodic grid, clarifies `5` perturbed evals `+ 1` baseline (unless reused) / `10` central, and qualifies `4225` as asymptotic flop ratio.
  - `PAIR-II-08` (`sol:II_3_4`): Clarifies `d/dtheta` vs `d/dt`, proves `n*2^-n` strictly decreasing for integer `n >= 2` via ratio `(n+1)/(2n) <= 3/4 < 1` + decreasing `2^-n`, confirming unique max `sqrt(65)/2` at `n=1`.
  - `PAIR-II-09` (`ex:II_4_2`, `sol:II_4_2`): Explicitly states Armijo merit `phi(z) = |g(z)|` (`c_1 = 1e-4`), and distinguishes singular Newton starting point `g'(0)=0, g(0)=-1` from a parameterized fold bifurcation.
  - `PAIR-II-10` (`sol:II_5_2`): Computes `ulp(2^-23) = 2^-75 = 2.646978e-23 s`, caveats absolute `t` reconstruction, and labels bracket as expected behavior of `alg:II_5_brent_ulp`.
  - `PAIR-II-11` (`ex:II_6_4`, `sol:II_6_4`): Distinguishes `max_events` operational abort from mathematical proof, and qualifies positive cycle delay as sufficient (not necessary) for coupling-graph zero-time cycles (not internal loops or finite-time Zeno).

---

## 4. Independent Python Numerical & API Verification (`$TMPDIR`)

All numerical checks were independently executed in Python against `argesim_benchmarks` and `nsa_devs`:
- `PAIR-I-01`: `y_true = 18.19591979`, `rel_err_ok = 0.17563936465`, `y_wrong_exact = 2.13737e-216`, `y_wrong_euler = -14970.0`, `rel_err_wrong = 823.711914` (`82371.19%`).
- `PAIR-I-04`: `h_opt_glob = 6.544205e-6`, `h_opt_loc = 8.034853e-6`.
- `PAIR-I-06`: `R3(-0.5) = 29/48`, `R2(-0.5) = 463/768`, `y2^[3] = 841/2304 = 0.365017361111`, `err_2 = 0.0028620801`, `ratio = 12.07028`.
- `PAIR-I-07`: `r=0.5 -> 0.4375`, `r=1.0 -> 1.1666667`, `r=2.0 -> 2.8`, `v1 = 1.0095`.
- `RK4` 8 order conditions: all 8 exact `[1, 1/2, 1/3, 1/6, 1/4, 1/8, 1/12, 1/24]`.
- `Airy` bounds: `[0.4555445260815, 0.4555445260823]` (width `7.928e-13`).
- `Peano` (`ch03:300`): `2000/(12*32^2) = 0.1627604167`.
- `ESDIRK 3/2a`: `_GAMMA = 0.435866521508459` (poly residual `2.776e-17`), `_ROWS` matches `eq:I_7_esdirk32_tableau` & `eq:II_3_esdirk_tableau`, `R(-100) = -0.026455`, `R(-1e6) = -2.869752e-6`.
- `ch05`: `Stoermer-Verlet` LB-01 (`ch05:302`): `t=1.0 -> E=0.2494836313` (`-0.21%`), `t=10.0 -> E=0.2494752259` (`-0.21%`), band `[0.249375, 0.250000]`; `explicit.py:euler(step=0.01, T=10.0)`: `1001` steps (`t_1000=9.9999999999998312`, `last_dt=1.688e-13 s`); `ch05:335` (`m=k=q0=1, v0=0, h=0.2, n=500`): closed-form `-(s^2/4)*sin^2(2*n*asin(s/2))` matches `3.105e-15`, bound `0.01`, observed max `0.00999982`, signed terminal `-0.00126443`, Euler `1.04^500 - 1 = 3.286016e8`, critical `s=2` `(q0=0, v0=1)` grows `E_5 = 50.5`.
- `ch06` `rk23`/`rk45`: `(31, 2, 100, 5.704e-7)` and `(5, 1, 37, 8.717e-8)`.
- `C13` (`ch02`, `ch04`): probe `xc_dd = -13.5724, alpha_dd = 1.9462, fc_dot = 0.0`; `tan(alpha_ss) = fd/(ml*g)` residual `2.276e-15`.
- `PAIR-II-01`: `lambda = 9.288`, `lambda_dot = -21.1896 s^-3`; `rhs_vertrag.cpp` confirmed.
- `PAIR-II-04`: `natural = [-11/64, 13/64]`, `horner = [-9/64, 7/64]`, `q(1/8) = 5/64`, `q(3/8) = -3/64`.
- `PAIR-II-10`: `math.ulp(2.0**-23) == 2.0**-75 == 2.64697796e-23`.
- `ch17` coupled QSS1 (`bsp:II_7_coupled_qss1_calendar`): `times = [0.0, 0.25, 0.583333, 1.083333, 2.083333, 2.25, 3.0]`, `states` exact match; LB-01 `qss1/2/3` event counts `(388, 51, 22)` and errors `(4.871e-3, 8.455e-3, 3.665e-5)` exact match.
- `ch18`: `cqss1` (`[0.0, 0.0, 0.105263]`, `[100.0, 100.0, 90.0]`), `mLIQSS1` (`det=1.206`, `q=[0.9141791, 0.08084577]`), `C01` (`liqss1: 23340/326776/1.547e-2`, `liqss2: 33112/596043/1.858e-2`, `mliqss1: 23341/326776/1.547e-2`, `liqss_bdf(rtol=1e-4, atol=1e-6): 540/23218/1.927e-2`), `C21` (`149` events, `uC=0.010327 V`, `i=1.279e-5 A`).
- `ch19`: `LadderQueue(threshold=2)` on `{0.1, 0.2, 0.8, 0.9, 1.0, 4.0}` yields `first=0.1`, `resizes=2`.
- `ch22`: `compute_scaling_metrics(serial_seconds, parallel_seconds, workers, *, scaling_type='strong', topology=None) -> ScalingMetrics` matches `alg:II_12_scaling_metrics` 100%.

---

## 5. Prose Hygiene, Labels, and Bibliography Integrity

Checked across all 28 `.tex` files in `book/canonical/band1/`, `book/canonical/band2/`, `book/canonical/appendices/appE_band1*.tex`, and `book/canonical/appendices/appE_band2*.tex`:
- **Pure 7-bit ASCII:** PASS (`0` non-ASCII bytes).
- **Zero `(Niveau ...)` tags:** PASS (`0` matches).
- **Zero internal ticket IDs (`M8-`, `V11-`, `DID-`, `PAIR-`, `WP-M10`, `CLOUD-`):** PASS (`0` matches).
- **Zero Markdown `**` bold markers:** PASS (`0` prose matches).
- **Zero duplicate `\label{...}` in Band I, Band II, App E Band I/II:** PASS (`0` duplicates).
- **All `\cite{...}` keys valid in `book/canonical/*.bib`:** PASS (`0` missing keys across `113` BibTeX entries).
- **All cross-reference targets present:** PASS (`0` unresolved labels).
- **`\texttt{...}` straight double-quote scan:** FAIL in Band I (`ch01:298`, `ch09:103` -- see Defect #1); PASS in Band II (`0` matches).
- **Open Gate (`W08`):** Final PDF visual/typography inspection (running headers, box label numbers, `tabularx` layout, blank versos) remains deferred/open until M13 XeLaTeX build.
