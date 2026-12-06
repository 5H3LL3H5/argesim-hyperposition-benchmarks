# WP-M10 Gate 2 Independent Challenger Report

- **Target Repository:** `/home/lstenzel/teamwork_projects/argesim_hyperposition_benchmarks`
- **Branch / HEAD:** `rev/m10-math-didactics` at `fe1df7330c22101437b247d2166e4ffb89d5d657` (evaluating commits `0689c75`, `8533f40`, `0f8dc8c`, `fe1df73`)
- **Role:** `WP-M10-GATE-CHALLENGER` (independent cold-start empirical Gate 2 verification)
- **PDF Compile Policy:** No PDF compiles executed (`max_heavy_tasks=0`, no GitHub Actions triggered)
- **Verdict:** **`CHALLENGE_PASS_OPEN_PDF_GATE`**

---

## 1. Executive Summary

All independent symbolic (`fractions.Fraction`), numerical, differential, and state/traceability probes at `fe1df73` passed with zero mathematical counterexamples, zero code-vs-prose parameter mismatches, and zero non-visual `confirmed` findings across `band1`, `band2`, `band3`, `appendices`, `cross_volume`, or `gesamtausgabe`. All five targeted `pytest` suites (`55/55` tests in `ops-venv312`), `W01` (`49` units), `W02` (`9/9`), `W03` (`7/7` `PROOF-01..07`), `verify_traceability.py`, `merge_revision_state.py --check`, `check_ascii.py`, and `project_control.py` (`validate-dag`, `check-drift`) passed.

Two non-blocking technical observations were recorded during adversarial probing:
1. **`ch05` Verlet phase-error convention (`+0.16909 rad`):** At `n=500, s=0.2`, the true modified-frequency phase shift is `500 * 2 * arcsin(0.1) - 100 = +0.167421 rad`, whereas `ch05:346` reports the raw Euclidean phase-plane angle difference `atan2(-v_500, q_500) - 100 (mod 2*pi) = +0.169088 rad`. This matches the same Euclidean phase-plane measurement used for Euler (`-1.302220 rad`) and RK4 (`-0.001314 rad`) in `ch05:335-342` and is internally consistent.
2. **`ch24:132` C21 bound `|b| < 0.05960 V => z < 0.1 V`:** Direct inversion of the algebraic fold `b(0.1 V) = 0.1 - R_2 * I_S * (exp(0.1 / U_T) - 1)` yields `0.099991 V`, whereas `0.05960 V` arises from the continuous RLC $L_1$ impulse-response gain bound cited in the legacy Band III derivation. No contradiction exists in `appB` or `ch24`.

---

## 2. Numerical & Symbolic Differential Probes

All scripts were executed in isolated `$TMPDIR` (`/home/lstenzel/.cache/argesim-tmp/b992c7f5-4a8b-4222-8eae-148b47762895/wp_m10_gate_challenger`) using `/home/lstenzel/argesim-findings-review-v922/ops-venv312/bin/python` (Python 3.12.12, NumPy 2.2.6, SciPy 1.17.1, PyTorch 2.8.0+cpu).

### 2.1 `ch05` & `explicit.py` (RK4, Stormer-Verlet, Euler)

- **Symbolic `Fraction` expansion of `|R_4(i*s)|^2`:**
  Expanding `Re(R_4(i*s)) = 1 - s^2/2 + s^4/24` and `Im(R_4(i*s)) = s - s^3/6` via exact rational polynomial arithmetic yielded degree `0..8` coefficients:
  `['1', '0', '0', '0', '0', '0', '-1/72', '0', '1/576']`, matching `1 - s^6/72 + s^8/576 = 1 - s^6*(8 - s^2)/576` identically (`0` residual).
- **Regime check across `s`:**
  - `0 < s < 2*sqrt(2)`:
    - `s = 1/10`: `57599999201/57600000000 = 0.999999986128472 < 1`
    - `s = 1/5`: `224999801/225000000 = 0.999999115555556 < 1`
    - `s = 1`: `569/576 = 0.987847222222222 < 1`
    - `s = 2`: `5/9 = 0.555555555555556 < 1`
    - `s = 14/5`: `3045029/3515625 = 0.866141582222222 < 1`
  - `s = 2*sqrt(2) = 2.828427124746190`: `|R_4(i*s)|^2 = 1.0000000000000013` (exact algebraic root of `8 - s^2 = 0`).
  - `s > 2*sqrt(2)`:
    - `s = 283/100`: `5805720252455302241/5760000000000000000 = 1.007937543829045 > 1`
    - `s = 3`: `145/64 = 2.265625000000000 > 1`
- **500-step harmonic oscillator (`m=k=1, q0=1, v0=0, h=0.2, T=100, s=0.2`):**
  - `explicit.py:rk4`: `500` steps, terminal relative energy error `(E_500 - E_0)/E_0 = -4.4212465186e-04`, matching `|R_4(0.2*i)|^1000 - 1 = -4.4212465187e-04` (reported `-4.42125e-4` / `-0.0442125%`), Euclidean phase error `-0.001314 rad` (reported `-0.00131 rad`).
  - `explicit.py:euler`: `500` steps, `(E_500 - E_0)/E_0 = +3.286016e+08`, matching `(1 + 0.04)^500 - 1 = +3.286016e+08`, Euclidean phase error `-1.302220 rad` (reported `-1.30222 rad`).
  - Kick-Drift-Kick Stormer-Verlet loop vs closed form `-s^2/4 * sin^2(2*n*arcsin(s/2))` across `n=0..500`: `max|loop - closed_form| = 3.105e-15`; theoretical amplitude bound `s^2/4 = 0.010000`; observed `max|(E_n - E_0)/E_0| = 0.00999982`; signed terminal error at `n=500` is `-0.00126443`; Euclidean phase angle `atan2(-v_500, q_500) - 100 (mod 2*pi) = +0.16908813 rad` (reported `+0.16909 rad`), while modified-frequency phase advance `500*2*arcsin(0.1) - 100 = +0.16742116 rad`.
- **LB-01 energy table (`tab:I_5_energie`, `m=2.0 kg, k=8.0 N/m, q0=0.25 m, v0=0, E0=0.25 J`):**
  - `explicit.py:euler(h=0.01, T=10.0)`: `1001` steps, `t_1000 = 9.9999999999998312 s`, final remainder step `1.687539e-13 s`, `E(1 s) = 0.2602006125 J`, `E(10 s) = 0.372926347063 J` (matches `0.3729263471 J` and `1.69e-13 s` in `ch05:300,310`).
  - `explicit.py:euler(h=0.05)`: `200` steps, `E(1 s) = 0.3050475100 J`, `E(10 s) = 1.8290044630 J`.
  - `explicit.py:rk4(h=0.05)`: `200` steps, `E(1 s) = 0.2499999306 J`, `E(10 s) = 0.2499993064 J`.
  - Stormer-Verlet (`h=0.05`): `200` steps, `E_1 = 0.249993765625 J`, `E(1 s) = 0.2494836313 J`, `E(10 s) = 0.2494752259 J`, oscillation band `[0.249375, 0.250000] J`.
  - `explicit.py:rk45(rtol=1e-4, atol=1e-7)`: `37` steps, `E(1 s) = 0.2499935938 J`, `E(10 s) = 0.2499013393 J`.
  - `explicit.py:rk45(rtol=1e-8, atol=1e-10)`: `242` steps, `E(1 s) = 0.2499999989 J`, `E(10 s) = 0.2499999867 J`.

### 2.2 `ch33` C13 MPC KKT & Equilibrium (`M8-B3B-007` / `V11-CLOUD-003`)

- **Exact `Fraction` 2-step condensed QP (`ch33:182-218`):**
  - `H = [[173/80, 23/32], [23/32, 81/160]] = [[2.1625, 0.71875], [0.71875, 0.50625]]`, `det(H) = 14801/25600 = 0.5781640625`.
  - `g = [-5, -5/4] = [-5.0, -1.25]`.
  - Unconstrained solution `U_unc = -H^{-1} g = (2200/779, -1200/779) = (+2.824134, -1.540436)`.
  - Constrained candidate `U* = (1, 85/81) = (1.0, 1.049383)` satisfies box `|u_j| <= 1.5` and rate bounds `|u_0| <= 1.0`, `|u_1 - u_0| = 4/81 <= 1.0`.
  - Exact gradient `nabla J(1, 85/81) = (-26999/12960, 0) = (-2.083256173, 0)` (points left toward decreasing `u_0`); negative gradient `-nabla J(1, 85/81) = (+26999/12960, 0) = (+2.083256173, 0)` points strictly right against the active upper bound `u_0 <= 1.0`, yielding positive KKT multiplier `mu_{0,max} = +26999/12960 > 0` and vanishing second component. Unique global KKT optimality verified.
- **Continuous 5D C13 equilibrium (`f_d = -40 N`):**
  - Exact equilibrium: `alpha_ss = -40 / (100 * 9.81) = -40/981 rad = -0.04077472 rad (-2.3362 deg)`, `u_ss = +40.0 N`.
  - Residual against `c13_linear_matrices(C13Parameters())`: `||A_c x_eq + B_c u_ss + B_dc f_d||_inf = 6.939e-17`.
- **Closed-loop differential run (`argesim_benchmarks.solvers.control.crane_c13`, runtime `3.28 s`):**
  - `C13StandardMPC` (`t=25 s`, `f_d=-40 N` for `t >= 8 s`): `x_c(25) = 2.5046 m`, offset `0.49541 m`, `u(25) = +40.0156 N`, `|alpha(25)| = 0.04077 rad` (exact match to `ch33:226,300`).
  - `C13OffsetFreeMPC` (`t=25 s`, `f_d=-40 N` for `t >= 8 s`): `x_c(25) = 2.9980 m`, offset `0.00197 m`, `d_hat = -39.78 N`, `|alpha(25)| = 0.04076 rad` (exact match to `ch33:169,301`).
  - `Surrogate-Guarded` (`t=22 s`, `3x` payload mismatch + `-120 N` pulse): `max|alpha| = 0.2101 rad`, offset `0.01006 m`, `fallbacks = 217` (exact match to `ch33:171,297`).

### 2.3 `ch30` & `operators.py` SFNO Prototype (`V11-CLOUD-005` / `DID-004`)

- **Independent `_legendre_basis(4, 4)` recomputation:**
  - Equispaced interior-node composite trapezoidal rule `theta_j = j*pi/5` (`j=1..4`), `w_j = sin(theta_j)*pi/5` yields discrete sphere area `2*pi*sum(w) = 12.150207593466057 != 4*pi = 12.566370614359172` (matches `ch30:132` and `operators.py:358,392`).
  - Normalized `P_0..P_3` weighted Gram matrix `G_{l,k} = <P_l_tilde, P_k_tilde>_w`:
    - `G_{0,2} = G_{2,0} = -0.089170` (reported `-0.0892` in `ch30:132`),
    - `G_{1,3} = G_{3,1} = -0.231353`,
    - `max|G_indep - fwd @ inv| = 1.787e-08`.
- **Modal truncation & SO(3) non-equivariance probes:**
  - Passing even high-degree latitude mode `P_4(cos theta)` through `SphericalHarmonicConv2d(1, 1, l_max=2, m_max=2)` with only `w[0,0,0,0,0] = 1.0` active produces non-zero leakage `||y|| = 0.065745` (because `<P_4, P_0>_w != 0`).
  - Evaluating `SFNO2d` on `Z = cos(theta)` (`||out(Z)|| = 7.133258`) vs rotated `X = sin(theta)*cos(phi)` (`||out(X)|| = 7.041108`) confirms loss of exact SO(3) rotational equivariance due to missing `P_l^m` coupling.
- **All 10 NO families + `ModalPhysicsOperator` forward pass & parameter counts:**
  All families instantiated via `build_operator` and produced strictly finite (`0` NaN/Inf) output tensors matching the exact parameter counts reported in `ch30`:
  `FNO1d` (`19857`), `FNO2d` (`29752` study / `199714` default), `TFNO2d` (`3024` study `rank_ratio=0.5` / `7714` default), `SFNO2d` (`15352` study / `101410` default), `UNO2d` (`29154` study / `202306` default), `UQNO2d` (`29964` study / `200244` default), `LocalNO2d` (`31132` study / `205042` default), `CoDANO2d` (`19153` study / `33489` default), `FNOGNO` (`21428` study / `78276` default), `GINO` (`21528` study / `78388` default), `ModalPhysicsOperator` (`3`).

### 2.4 `appB` `M8-B3A-023` Parameter & Equation Consistency

- **`C21` RLC-diode (`c21_state_events.py`, `ch08`, `ch24`, `appB:248`):**
  - Default parameters (`R1=1000`, `R2=20`, `L=25.3e-6`, `C=100e-9`, `I_S=1e-8`, `U_T=0.026`, `f=150e3`, `u0(t)=-sin(2*pi*f*t)`) match across `c21_state_events.py`, `ch08`, `ch24`, and `appB`.
  - Turning point: `z* = U_T * ln(U_T/(R2*I_S)) = 0.306158 V`, `b_turn = z* - U_T + R2*I_S = 0.280158 V` (`dF/dz = 2.22e-15`, `F(b_turn, z*) = 3.82e-17`).
  - Two roots at `b = 0.20 V`: `0.200446 V` and `0.352082 V` (matching `ch24:132`).
  - `simulate_c21_rlc_diode(SHOCKLEY_DAE)` over `500 us`: `149` switched events, `max_alg_res = 3.469e-18`.
- **`C07` (`c07_constrained_pendulum.py`, `appB:167-168`):** `m=1.02 kg`, `l=1.0 m`, `l_p=0.7 m`, `l_s=0.3 m`, `d=0.2 kg/s` (and `d=0` undamped test), `g=9.81 m/s^2`, `phi_p = -pi/12`, jump `L_1*omega^- = L_2*omega^+` -- exact match.
- **`C12` (`c12_collision_processes.py`, `appB:197`):** Catalog standard `d=1.0 m, a=1.0 m, v0=1.0 m/s` cleanly separated from exercise `ex:III_2_3` variant (`r=0.05 m, d=0.10 m, g_i(0)=0`); `e=1.0` gives `3` collisions and `[0,0,0,1]`; `e=0.2` gives `13` collisions -- exact match.
- **`C19R` (`c19_groundwater.py`, `appB:238`):** `eta=0.25, b=10 m` (`eta*b = 2.5`), `vx = 1e-5 m/s = 0.864 m/d`, `alpha_L=alpha_T=0.05 m`, `Dx=Dy=5e-7 m^2/s = 0.0432 m^2/d`, `lambda = 1e-6*ln(10) s^-1`, `m_dot = 2.0 mg/s`; grids `65x33` (`dx=0.25 m`), `71x41` (`dx=dy=1.0 m`), and `10x6, 19x11, 36x21` (`dx=8,4,2 m` at `x=50 m`) -- exact match.

---

## 3. State, Traceability & Adversarial Gate Probes

| Check / Command | Result | Key Evidence |
|---|---|---|
| `findings_db_v11.json` non-visual `confirmed` (`band1`/`band2`/`band3`/`appendices`) | **PASS (`0`)** | `164` total: `128` `awaiting_verification`, `28` `visual_engineering` `confirmed` (M11), `8` `labs`/`software` `confirmed` (`V11-CLOUD-019..026`, M12), `0` non-visual `confirmed` across books/appendices |
| `"KDD 2027"` / `"KDD~2027"` in `book/` | **PASS (`0`)** | `grep -rn` across `book/` returned `0` occurrences (`bib_band3.bib` and `appF` cleaned in `0f8dc8c`) |
| `python3 scripts/check_ascii.py` | **PASS** | `2353` files checked (`317` legacy allowlisted), `0` unallowlisted non-ASCII files |
| `W01` (`w01_full_chapter_audit.py --dry-run --json`) | **PASS** | `49` units (`34` chapters, `3` frontmatter, `12` appendices), `appE` aligned (`142/142`), citations ok (`113/113`) |
| `W02` (`w02_leitbeispiel_continuity.py --require-specs --dry-run --json`) | **PASS (`9/9`)** | `9/9` complete threads (`LB-01..LB-09`) |
| `W03` (`w03_mathematical_reconstruction.py --dry-run --json`) + `PROOF-01..07.json` | **PASS (`7/7`)** | `7` reconstructions loaded (`PROOF-01..07` all `reconstructed_pass`, `0` pending) |
| `python3 scripts/verify_traceability.py` | **PASS** | `48` record(s) across `7` file(s) |
| `python3 scripts/merge_revision_state.py --check` | **PASS** | `findings=22 coverage=5 traceability=7 figures=4` |
| `python3 tools/review_workflows/project_control.py validate-dag` | **PASS** | `31` work packages, `57` edges, `0` errors |
| `python3 tools/review_workflows/project_control.py check-drift` | **PASS** | `status=clean`, `drift_count=0` |
| `ops-venv312/bin/python -m pytest` (5 suites) | **PASS (`55/55`)** | `test_pr106_codex_energy.py`, `test_project_control.py`, `test_resource_controller.py`, `test_v11_workflows_and_state.py`, `test_sciml_operators.py` all passed in `18.17 s` |

---

## 4. Gate Verdict

**`CHALLENGE_PASS_OPEN_PDF_GATE`**

All mathematical, differential, symbolic, parameter-consistency, state-integrity, and regression-suite probes at `fe1df73` passed cleanly. Only the deferred Docker XeLaTeX 4-book PDF rebuild / `W08` visual verification gate (and M11 visual / M12 lab work packages) remain open per milestone plan.

---

## 5. Final Gate 2 Challenge Re-Check at HEAD `39cfa029` (Code/TeX `82de9589`)

- **Re-Check HEAD / Commit:** `39cfa029ed262b1f8d7b4effc9d25b110ad9e94a` (W03B repair commit `82de9589088b9711557b47c4b06f730e8b63c722`, branch `rev/m10-math-didactics`)
- **Re-Check Verdict:** **`CHALLENGE_PASS_OPEN_PDF_GATE`**

### 5.1 `ch26` C19R Continuous Injection Green Integral (`eq:III_4_green`) & RK4 Shu-Osher

- **2D Spatial & Age Integration (`t = 10 d`, `lambda = 0`, `vx = 0.864 m/d`, `Dx = Dy = 0.0432 m^2/d`, `mdot = 172800 mg/d`, `eta*b = 2.5 m`):**
  Clustered Gauss-Legendre integration over `(x, y) in [-8, 18] x [-8, 8]` and transformed age `a = u^2` over `u in [0, sqrt(10)]` reproduced:
  - Total mass: `M = 1728000.000301 mg` (exact `1,728,000 mg`).
  - Center of mass: `E[X] = 4.319999999 m` (exact `0.5 * vx * t = 4.32 m`).
  - Transverse spread: `sigma_y = 0.657267069 m` (exact `sqrt(Dy * t) = sqrt(0.432) = 0.657267069 m`).
  - Reference point `c(5, 0, 10 d)`: `scipy.integrate.quad` = `45021.62309881 mg/m^3` vs `c19_homogeneous_transient(5.0, 0.0, 864000.0)` = `45021.62309881 mg/m^3` (`diff = 1.455e-11`).
- **RK4 Shu-Osher Matrix `A(I + r A)^{-1}` (`Fraction` exact check):**
  For classical RK4 Butcher matrix `A` (`A^4 = 0`), `(A^2)_{3,1} = 1/4` and `(A^3)_{3,1} = 0` (1-indexed), so `A(I + r A)^{-1} = A - r A^2 + r^2 A^3` has `(3, 1)` entry `-r/4 < 0` for every `r > 0` (verified at `r = 1/10 -> -1/40`, `r = 1 -> -1/4`, `r = 5 -> -5/4`; `(4, 2)` entry is `-r/2`), confirming zero radius of absolute monotonicity (`ch26:85`).

### 5.2 `ch27` D2Q9 BGK Positivity Counterexample (`ch27:35`)

- Full 9-velocity D2Q9 check with `f_5 = f_7 = rho/2`, all other `f_i = 0`, `w_5 = 1/36`:
  - `rho = 1`, `u = (0, 0)`, `f_5^{eq} = rho/36`.
  - At `tau = 0.5768 = 721/1250`: `f_5^* / rho = 1/2 - 17/(36 * tau) = -2068/6489 = -0.318693173062 < 0` (matches `-0.3187 * rho < 0` in `ch27:35`).

### 5.3 `ch18` LIQSS / mLIQSS Counterexamples (`ch18:74,112`)

- **`p = 2` LIQSS sign-change vs root existence (`ch18:74`):**
  With `p=2, a_ii = -1, u = 0, x_0 = 2, dq = 0.5, q_old(s) = 2.5 + s`:
  `d_0 = a_ii * q_old'(0) = -1`, `q_fut = 1.5`, `d_hat_fut = a_ii^2 * q_fut = +1.5`, so `d_0 * d_hat_fut = -3/2 < 0`; yet `q -> d_hat(q) = q` on `[1.5, 2.5]` has minimum `1.5 > 0` (zero roots on `[1.5, 2.5]`).
- **`mLIQSS` SPD `-A` non-monotone horizon (`ch18:112`):**
  For `A = [[-2, 1], [1, -2]]` (`-A` eigenvalues `[1.0, 3.0]`, strictly SPD), `x_0 = [0, 0]`, `u_0 = [1, -2]`, `dq = [0.1, 0.756]`:
  - `H = 0.0`: `q = (0.000000, 0.000000)`, max normalized band ratio `0.000000 <= 1` (`valid=True`).
  - `H = 1.0`: `q = (0.125000, -0.625000)`, `|q_1|/dq_1 = 1.250000 > 1` (`valid=False`).
  - `H = 1.9`: `q = (0.097787, -0.752959)`, `|q_1|/dq_1 = 0.977869`, `|q_2|/dq_2 = 0.995978 <= 1` (`valid=True`).
  - `H = 2.0`: `q = (0.095238, -0.761905)`, `|q_2|/dq_2 = 1.007811 > 1` (`valid=False`).

### 5.4 `appC` Counterexamples & Re-Check Regression Suite

- **DAE continuation finite-time blowup (`appC:283`):** `g(t, z) = (1 - t) z^2 - z = 0` on `t < 1` has branch `z(t) = 1/(1 - t)` satisfying `g(t, z(t)) = 0` and constant `g_z(t, z(t)) = 1`, yet `z(t) -> +infinity` as `t -> 1^-`.
- **Gronwall boundary exit without strict interior buffer (`appC:351`):** `f(x) = 2 * sqrt(max(x - 1, 0))` vanishes identically on `Omega = [-1, 1]` (`L = 0`), while `x(t) = 1 + t^2` solves `x'(t) = f(x(t))` from `x(0) = 1` (`p === 0, e_0 = 1, d = 0`) and leaves `Omega` for all `t > 0`.
- **Tests & Hygiene at `39cfa029`:**
  - `python3 -m unittest tests.test_argesim_c19 tests.test_grand_revision_infra tests.test_pr106_codex_energy tests.test_qss_calendar_regressions tests.test_qss_pdes_calendar -v`: **78/78 PASSED** (`6.314 s`).
  - `python3 scripts/check_ascii.py`: **PASS** (`2356` files checked, `317` legacy allowlisted).
  - `python3 tools/review_workflows/project_control.py check-drift`: **PASS** (`status=clean`, `drift_count=0`, DAG `31` WPs / `57` edges / `0` errors).

