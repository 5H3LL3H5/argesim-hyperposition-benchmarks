# WP-M10 Independent Gate 2 Verification Report (`Reviewer A+B+C+E+J+K`)

- **Verifier:** `WP-M10-GATE-VERIFIER` (Cold-Start Independent Verification Team: Reviewers `A`, `B`, `C`, `E`, `J`, `K`)
- **Branch & Target Commits:**
  - Branch: `rev/m10-math-didactics`
  - Verified `HEAD`: `39cfa029ed262b1f8d7b4effc9d25b110ad9e94a` (mailbox/progress/forecast sync at `82de958`)
  - W03B Code/TeX Repair: `82de9589088b9711557b47c4b06f730e8b63c722` (`ch18`, `ch19`, `ch26`, `ch27`, `appC`, `tests/test_argesim_c19.py`)
  - Band III `\texttt` Quote Fix: `0ed2b36f3c958571b231dc6518a9539152ae075f` (`WP-M10-03-TEXTTT`)
  - Prior audited snapshot: `fe1df7330c22101437b247d2166e4ffb89d5d657`
  - Surgical follow-up: `0f8dc8c88df04ac06d742f9f47c757c1e5407683`
  - Blind W03 & `appB` reconciliation: `8533f40`, `0689c75f1841a23b6486a4bab7d712b976550b0d`
  - Band III & Appendices deepening: `d1e773fde8c929d422ea7662fb2f4d06a4f4d5fb`
  - Band I W07 fixes: `022a629abf7a14b0d28f009fa4f282f608843ab0`
  - Systemic preamble/BibTeX/hygiene: `6a7a4a2bae41b8d79e5808893f0c398ca9550952`, `45592c8`
- **Workspace Discipline:** Strictly read-only toward all product `.tex`, `.py`, `.bib`, and state `.json` files (`findings_db_v11.json`, `progress.json`, `mailbox.json`). Zero PDF compiles and zero GitHub Actions triggered. Only the two review deliverables (`wp_m10_gate_verification.md`, `m10_reviewer_k.json`) were written. All temp work used disk-backed `$TMPDIR=/home/lstenzel/.cache/argesim-tmp/b992c7f5-4a8b-4222-8eae-148b47762895/wp_m10_gate_verifier`.
- **Verdict:** `M10_LOCAL_VERIFIED_OPEN_PDF_GATE` (Commits `0ed2b36f3c958571b231dc6518a9539152ae075f` and `82de9589088b9711557b47c4b06f730e8b63c722` resolved all Band III `\texttt{"..."}` babel-shorthand defects and all `SIGN_OR_BOUND_ERROR` / `ASSUMPTION_GAP` items from `CLOUD-W4-M10-BLIND-W03B` `#7430768588`; all Band I `022a629`+`0f8dc8c` mathematical/test items, all systemic `M8-GESA-001..007` source fixes, `M8-B1A-001`, `M8-B3B-008/009`, `appB` `M8-B3A-023`, all Band III & Appendix math/didactic/SciML/MPC repairs, `PROOF-01..07`, `findings_db_v11.json` 0-non-visual-confirmed invariant, `59/59` unit tests, and `G-DID-01`/`02`/`04`/`07` pass locally; PDF/AUX runtime checks remain explicitly **OPEN** for the M13 `W08` PDF gate and remote PR `#106` sync).

---

## 1. Post-Fix Re-Verification (`0ed2b36f3c958571b231dc6518a9539152ae075f`) -- PASS

- **Previously Flagged Finding (RESOLVED in `0ed2b36f3c958571b231dc6518a9539152ae075f`):**
  1. `book/canonical/band3/ch29_sciml_grundlagen_c18.tex:225`: `\texttt{pip install -e \textquotedbl{}.[operators]\textquotedbl{}}`
  2. `book/canonical/band3/ch30_neural_operators.tex:55,316`: `\texttt{norm=\textquotedbl{}ortho\textquotedbl{}}`
  3. `book/canonical/band3/ch30_neural_operators.tex:63,115,125,131`: `\texttt{einsum(\textquotedbl{}...\textquotedbl{})}`
  4. `book/canonical/band3/ch30_neural_operators.tex:367`: `\texttt{pip install -e \textquotedbl{}.[operators]\textquotedbl{}}`
  5. `book/canonical/band3/ch31_fehler_ood_uq_hybrid.tex:89,227`: `\texttt{Quantile(..., k/n, method=\textquotedbl{}higher\textquotedbl{})}`, `\texttt{pip install -e \textquotedbl{}.[operators]\textquotedbl{}}`
- **Independent Verification at `0ed2b36`:**
  - Brace-depth scan across all `book/canonical/**/*.tex` and `book/masters/**/*.tex`: **0** remaining straight `"` inside `\texttt{...}`.
  - `appD_neural_operators_tabellen.tex:92` German babel quotes (``"`Anker"'``, ``"`offen"'``) remain **intact**.
  - `tests/test_grand_revision_infra.py::TestQualityGatesAndPdfHelpers::test_no_straight_double_quote_inside_texttt` added and passes.
  - `python3 -m unittest tests.test_grand_revision_infra tests.test_pr106_codex_energy -v`: **40/40 tests PASS** (`5.875s`).
  - `python3 scripts/check_ascii.py`: **PASS** (`2356` files checked, `317` legacy allowlisted).
  - `m10_reviewer_k.json` updated to `"status": "verified"`, `"commit_sha": "0ed2b36f3c958571b231dc6518a9539152ae075f"`.

---

## 2. Band I Re-Verification (`022a629` + `0f8dc8c` + `#7430092243`) -- PASS

All Band I follow-up items from `wp_m10_12_verification.md` and Issue `#107` comment `#7430092243` were independently verified at `HEAD` `fe1df73`:
- **`ch01:298` & `ch09:103` quotes (`022a629`):** `\texttt{\textquotedbl{}euler\textquotedbl{}}`, `\texttt{\textquotedbl{}rk4\textquotedbl{}}`, `\texttt{\textquotedbl{}rk45\textquotedbl{}}`, and `\texttt{EventBracket(..., diagnosis=\textquotedbl{}time\_resolution\textquotedbl{})}` verified; 0 straight `"` remain inside `\texttt{...}` across all of Band I and Band II.
- **`ch10:165` FEM stiffness integral sign (`022a629`):** Explicitly separates diagonal `$\int_0^1 (\mp 1/\ell)^2 \ell\dd s = +1/\ell$` and off-diagonal `$\int_0^1 (-1/\ell)(+1/\ell)\ell\dd s = -1/\ell$`.
- **`ch05:285-350,555-575` & `ch08:200-220` (`022a629` + `0f8dc8c`):**
  - `explicit.py:63-79` `1001`-step explanation (`ch05:310`): `t_1000 ~ 9.999999999999831 s` in `binary64` with `1.69e-13 s` remainder step to `10.0 s` and `E(10s) = 0.3729263471 J` (`0.372926347063 J` in `test_pr106_codex_energy.py`).
  - RK4 stability/energy factor derivation (`ch05:335-341`): `R_4(\pm i s) = (1 - s^2/2 + s^4/24) \pm i(s - s^3/6)` and `|R_4(is)|^2 = 1 - s^6/72 + s^8/576 = 1 - s^6(8-s^2)/576`, proving strict artificial damping for `0 < s < 2*sqrt(2)`, unity at `s = 2*sqrt(2)`, growth for `s > 2*sqrt(2)`, and signed relative terminal error `-4.42125e-4` (`-0.0442125%`, phase `-0.00131 rad`; independent Python recomputation `-0.0004421246518440114`, phase `-0.00131434 rad`) at `s = 0.2, n = 500`.
  - Stoermer-Verlet closed-form energy deviation (`ch05:342-346`): `-(s^2/4)*sin^2(2*n*arcsin(s/2))` cleanly separates bound (`0.01 = 1.00%`), observed max (`0.00999982`), and signed terminal error (`-0.00126443`, phase `+0.16909 rad`; independent recomputation `+0.169088 rad`), noting `b = 1 - s^2/4` degenerating at `s = 2`.
  - Bidirectional `ch05 <-> ch08` Kick-Drift-Kick Verlet cross-reference (`ch05:342` -> `\kapref{ch:I_8}` / `\abschnref{sec:I_8_rattle}`; `ch08:206,212` -> `\kapref{ch:I_5}` / `\abschnref{subsec:I_5_stabilitaet_ausblick}` / `\abschnref{subsubsec:I_5_heizstab_verlet}`) and consistent distinction between exact modified quadratic energy (linear harmonic oscillator on `0 < s < 2`), bounded `O(h^2)` physical energy oscillation, finite-time formal backward error analysis (nonlinear smooth/analytic Hamiltonians), and exact energy preservation (implicit midpoint for quadratic Hamiltonians; discrete-gradient/AVF/projection methods in general).
  - **Dynamic Test Execution:** `python3 -m unittest tests.test_pr106_codex_energy -v` -> **11/11 tests PASS** (`0.813s`).
  - **Open Remote Gate (`V11-PR106-001`):** Local source/tests verified; remote PDF rebuild, `docs/band1-entry-revision` sync, and GitHub thread `PRRT_kwDOTi3Pns6_zzAh` closure remain OPEN for M13/M14.

---

## 3. Systemic 1-to-1 Verification (`M8-GESA-001..007`, `M8-B1A-001`, `M8-B3B-008/009`) & `appB` (`M8-B3A-023`)

| Finding ID | Sev | Source Target & Verified Fix at `fe1df73` | Runtime / PDF Status |
| :--- | :--- | :--- | :--- |
| `M8-GESA-001` | P1 | `book/canonical/preamble.tex:107-226`: `\seq_set_split:NVV \l_tmpa_seq \c_colon_str \l_tmpa_str` uses catcode-12 colon; `\arge_emit_resolved_target:nn` falls back to `#1` (`Vorwort` in `ch34:11`) when `\ref` label number is blank; `\loesungsverweis` infers `I`/`II`/`III` from `sol:I_/II_/III_`; `band{1,2,3}/00_frontmatter.tex` remove duplicate `Band X (...)` wrappers around `\volref`. | Source VERIFIED; AUX/PDF check (`0` false `Abschn. <ch/app>`, `Band I-III`, `Band X (Band`) **OPEN (M13 W08)** |
| `M8-GESA-002` | P1 | `book/canonical/preamble.tex:347-437,482-532,575-583`: `\newcounter{argedef,argesatz,argebsp,argealg,argeaufg}[chapter]` with `\thechapter.\arabic{...}` and `\refstepcounter` invoked before opening inner `tcolorbox` environments. | Source VERIFIED; AUX/PDF label-number binding check **OPEN (M13 W08)** |
| `M8-GESA-003` | P2 | `book/masters/gesamtausgabe.tex:7,70,73,101,119,139,159`: `\cleardoublepage` placed before all four `\part` dividers (`part:band1..appendices`) in `twoside` book mode; `\setcounter{tocdepth}{1}` condenses combined TOC. | Source VERIFIED; recto odd-page parity check **OPEN (M13 W08)** |
| `M8-GESA-004` | P2 | `book/canonical/preamble.tex:228-234`: `\kapitelbez{#1}{#2}` prints `Kapitel #1 (#2)` in Gesamtausgabe and `Kapitel #2` in standalone volumes; all 6 `appE_band{1,2,3}*.tex` files uniformly use `\section{Musterl\"osungen zu \kapitelbez{...}{...}}` across all 34 chapters without subtitle drift. | Source VERIFIED; PDF heading check **OPEN (M13 W08)** |
| `M8-GESA-005` | P2 | `book/canonical/band3/ch23..ch28`: All 6 chapters place `\begin{leitfrage}` at line 9 directly under `\chapter` (line 6) and start Section `X.1` at line 16; `0` `\section{Leitfrage:...}` remain across all 34 chapters. | **VERIFIED** |
| `M8-GESA-006` | P2 | Repo-wide scan across all 45 `.tex` files in `book/canonical/` (outside TeX comments): `0` occurrences of `M0-P*`, `M2-SOL*`, `ADR-*`, `R89-*`, `R90-*`, `PR #*`, `M8-*`, `V11-*`, `DID-*`, `PAIR-*`, `WP-M10`, `CLOUD-*`. | Source VERIFIED; PDF text scan **OPEN (M13 W08)** |
| `M8-GESA-007` | P3 | `band{1,2,3}/00_frontmatter.tex` (`tab:band{1,2,3}_leitbeispiele`) and `appB:37,80` use `>{\raggedright\arraybackslash}X`; `appB:73` wraps `\mbox{\LaTeX}`; `book/masters/*.tex` contain no `"v10.0"` cover badge. | Source VERIFIED; visual PDF inspection **OPEN (M13 W08)** |
| `M8-B1A-001` | P1 | `band1/00_frontmatter.tex:44` describes A-H as conceptual progression without mechanical template mandate; `0` `(Niveau ...)` tags across all 45 `.tex` files. | **VERIFIED** |
| `M8-B3B-008` | P0 | `book/canonical/bib_band3.bib:251-261` (`zhou2026pcmno`: Nannan Zhou, Guanmeng Xian, Ning Yang, `arXiv:2611.19753`, `note = {Preprint, arXiv:2611.19753}`) and `appF_literatur_und_rechenstand.tex:96` (`Preprint, \texttt{arXiv:2611.19753}`) contain **ZERO** `"KDD 2027"` claims; `ch31:136` matches affine feasible sets, tangential projection, and metric retraction scope. | **VERIFIED** |
| `M8-B3B-009` | P1 | `book/canonical/bib_core.bib:481-492` (`rahman2024codano`: all 12 authors, NeurIPS 37 2024, `doi = {10.52202/079017-3306}`, `eprint = {2403.12553}`) and `appF:99` (`NeurIPS 37 (2024), arXiv:2403.12553`) verified; `barman2026hno`, `abid2026wlno`, `alvez2026fmno`, `qiu2026residual`, `shikhman2026ood`, `lan2026fluxnet`, `lu2025rno`, `breitenecker1997c13`, `berner2026funcspace`, `ma2024uqno` verified; `0` missing keys across `113` BibTeX entries. | **VERIFIED** |
| `M8-B3A-023` | P1 | `book/canonical/appendices/appB_argesim_katalog_migration.tex`: `bm:C07` (167-168) reconciles `d=0.2 kg/s` vs `d=0` undamped jump variant and `L_1 omega^- = L_2 omega^+`; `bm:C12` (197-198) separates catalog standard (`d=1.0 m, a=1.0 m`) from `ex:III_2_3` (`r=0.05 m, d=0.10 m`), free gap `x_{i+1}-x_i-d`, `51/57`; `bm:C19R` (238) separates isotropic standard (`D=0.0432 m^2/d`) from `bsp:III_4_step_bound` (`D_x=0.864 m^2/d`) and `65x33`/`71x41`/`{8,4,2}m` grids; `bm:C21` (248) includes complete RLC-diode ODEs, `(i_L(0), u_C(0))=(0,0)`, `u_0(t)=-sin(2*pi*f*t)`, fold `z*=0.306158 V` (`0.306157533 V`), `b_turn=0.280158 V` (`0.280157733 V`), `149` switches in `500 us`. | Source/Math VERIFIED; page-150 blank PDF layout check **OPEN (M13 W08)** |

---

## 4. Band III, Appendices, `PROOF-01..07`, and `findings_db_v11.json` Audit

- **`M8-B3B-007` (KKT QP P0) & `V11-CLOUD-003` (`ch33` & `appE_band3_loesungen.tex`):**
  - `ch33:200-226`: `H=[[2.1625, 0.71875],[0.71875, 0.50625]]`, `det = 0.5781640625`, `g=(-5, -1.25)^T`, `U_unc=(+2.8241, -1.5404)^T`, active `u_0=+1.0` -> `u_1*=85/81 = +1.049383 N`, `grad=(-2.083256, 0)^T`. Line `218` accurately distinguishes gradient `(-2.083256, 0)^T` (pointing left toward decreasing `u_0`) from negative gradient `(+2.083256, 0)^T` (pointing right against `u_0 <= 1.0`). Line `226` derives `alpha_ss = -40/981 = -0.040775 rad`, `u_ss = +40.0 N`, distinguishes nominal `u_ref = 0`, and qualifies `u(25s) = +40.0156 N` / `0.4954 m` as observed in `C13StandardMPC`. Line `130` qualifies expectation behavior under linearity in the unconstrained interior with unbiased estimation.
  - `appE_band3_loesungen.tex:218-232` (`sol:III_11_2`): `u_1* = -35/162 = -0.216049 N` ("weniger stark negativ"), `grad = (-0.074035, 0)^T`, `mu_{0,max} = +0.074035 > 0` verified.
- **`V11-CLOUD-005` & `DID-004` (`ch30`, `operators.py`, `tests/test_sciml_operators.py`):**
  - `ch30:96-248`: All 10 Neural Operator families individually presented with tensor walkthroughs, `tab:III_8_proto_vs_pub`, and `tab:III_8_10axis`. `ch30:70-87` formulates the 3-part telescoping split cleanly for general nonlinear operators without linearity assumptions. `ch30:101,128-133` & `operators.py:350-444` accurately describe `SFNO2d` / `SphericalHarmonicConv2d` as a separated ordinary-Legendre prototype using an interior-node composite trapezoidal rule (`theta_j = j*pi/(H+1)`, zero endpoint weights, `H=4` sphere area `12.150207593466057`, `P0/P2` Gram `-0.08917048276608514`), explicitly lacking full `S^2` rotational equivariance and unconditional anti-aliasing across GELU.
  - **Dynamic Test Execution:** `/home/lstenzel/argesim-findings-review-v922/ops-venv312/bin/python -m pytest --basetemp="$TMPDIR/pytest_ops" tests/test_sciml_operators.py tests/test_cp2_operators.py -v` -> **15/15 tests PASS** (`7.90s`).
- **`M8-B3B-012`, `V11-CLOUD-008`, `V11-CLOUD-028/029`, `appE_band3`:**
  - `ch31:74-166,332`: `eq:III_9_conformal_score` includes `\max_{\xi \in \Omega_h, c}` for `sample_max`; `69.57% = 16/23` gap explained via finite-sample Beta-Binomial variance (`n=19, n_test=23`) and non-i.i.d. `ParameterHoldoutSplit`; `eq:III_9_lagrange_proj` and `eq:III_9_dual_cert` derived cleanly; `ex:III_9_3` title aligned.
  - `appC:302-379`: `satz:appC_spursatz` proves uniform `C([0,L])` bound, AC representative via `F(x) = \int_0^x v(s) ds`, and `H_0^1(0,L) = ker(\gamma_0)`; `satz:appC_gronwall` explicitly requires continuous piecewise `C^1` / AC `p(t)`, handles hybrid jump resets, and specifies convex domain containment.
  - `appD:86-93,210,227` & `ch30:431`: `RNO 421^2` accuracy-gate footnote (`1/2` failed), `C_Daten = 0.0431 s`, and per-seed break-even mean `(4516+3844)/2 = 4180` / `POD-Linear = 334` verified against `m4_sciml_operator_study.json`.
  - Exercise-to-solution alignment: **54/54** Band III exercises aligned in `appE_band3*` (**142/142** across entire book).
  - `PROOF-01..PROOF-07.json`: All 7 files exist with `status = "reconstructed_pass"` (`reviewer_a_math`).
  - `findings_db_v11.json`: `164` total (`128` `awaiting_verification`, `36` `confirmed`: exactly `28` M11 `visual_engineering` + `8` M12 `labs`/`software`). **Zero** non-visual `confirmed` findings remain in `band1`, `band2`, `band3`, or `appendices` (`P0`-`P3`).
  - Cross-references, ASCII & BibTeX: `scripts/check_ascii.py` PASS (`2353` files); `1487` unique labels, `0` duplicate labels, `0` unresolved cross-refs across all 45 canonical `.tex` files; `0` missing `\cite` keys across `113` BibTeX entries; `0` Markdown `**` bold markers outside Python listings/code.

---

## 5. Adjudication of Cloud Candidate Reports (`#7430376815` & `#7430596594`)

1. **`CLOUD-W4-M10-VERIFY-SYS` (`#7430376815` at `0689c75`):**
   - **Confirmed claims corroborated at `fe1df73`:** Band I `022a629` fixes (`ch01:298`, `ch09:103`, `ch10:161-168`, `ch05:300-310,335-339`), `preamble.tex` catcode-12 colon and `\refstepcounter`, `rahman2024codano` `arXiv:2403.12553` / NeurIPS 37, and `appB` `C07`/`C12`/`C19R`/`C21` equations/turning point (`z*=0.306157533 V`, `b_turn=0.280157733 V`).
   - **Open items from `#7430376815` resolved at `fe1df73`:** (i) Unsubstantiated `"accepted at KDD 2027"` removed from `zhou2026pcmno` in `bib_band3.bib:260` and `appF:96` (`0f8dc8c`); (ii) `appF_lehrplan_kompetenzmatrix.tex` was an invalid offer path (canonical file is `appF_literatur_und_rechenstand.tex`), and all 7 `M8-GESA-001..007` findings are individually mapped and source-verified in Section 3 above; (iii) Band I RK4 energy factor and `ch05 <-> ch08` Verlet cross-reference integrated and tested in `0f8dc8c`.
   - **Still open for M13:** XeLaTeX AUX/glyph/hyperlink/layout PDF checks (`W08`).
2. **`CLOUD-W4-M10-VERIFY-B3-THY` (`#7430596594` at `0689c75`):**
   - **Confirmed claims corroborated at `fe1df73`:** `ch33:200-226` KKT QP algebra (`U=(1, 85/81)`, `grad=(-2.083256, 0)`), `alpha_ss=-40/981`, `u_ss=+40 N`, `ch30` 10 NO families, `SFNO` `H=4` area (`12.150207593466057`) & Gram (`-0.08917048276608514`), `appC:351,364`, `appD:181,198-210`, `appA:181,248`, and `ch23..ch28` `leitfrage` placement.
   - **Precision/doc/test notes from `#7430596594` resolved in `0f8dc8c`:** `ch33:218` negative gradient wording, `ch33:226` observed-simulation qualification for `u(25s)=+40.0156 N`/`0.4954 m`, `ch33:130` unbiased-estimator & interior-linearity qualification, `ch30:70-87` nonlinear telescoping error split, `ch30:101,131-132` & `operators.py:350-444` prototype/trapezoidal/non-orthogonality/non-equivariance/anti-aliasing updates, and `tests/test_sciml_operators.py:144-225` test expansion (15/15 pytest PASS).
   - **Band III editorial check (Reviewer K):** The 10 straight `"` inside `\texttt{...}` in `ch29:225`, `ch30:55,63,115,125,131,316,367`, and `ch31:89,227` flagged at `fe1df73` are now **RESOLVED** in `0ed2b36f3c958571b231dc6518a9539152ae075f` with regression test `test_no_straight_double_quote_inside_texttt` (`G-DID-07` PASS).
3. **`CLOUD-W4-M10-BLIND-W03B` (`#7430768588` at `0689c75`/`fe1df73`) -> RESOLVED IN `82de9589088b9711557b47c4b06f730e8b63c722` (sync `39cfa02`):**
   - **`ch18` (`def:II_8_liqss` & `mLIQSS`, lines 66-76, 112):** Explicitly frames predictor differentiation along the continuous local extension `y_i'(s) = a_{ii} y_i(s) + u_i(s)` from `y_i(0) = q_fut`; separates `p=1` monotonicity (`a_{ii} < 0`, frozen `u_i`) from `p > 1` (explicit `p=2, a_{ii}=-1, u=0, x_0=2, dq=0.5, q_old(s)=2.5+s` counterexample); and replaces maximal-horizon claim with *a feasible horizon* backed by the verified non-monotone `A=[[-2,1],[1,-2]]`, `u=(1,-2)^T`, `dq=(0.1, 0.756)` counterexample (`H=0, 1.0, 1.9, 2.0`).
   - **`ch19` (lines 32-42, 57-65, 79-98, 230, 295):** `eq:II_9_bag_cost` uses `M_max` and qualifies single logical `pop` vs `z >> 1` stale tombstones (amortized under `M > max(64, 2N+32)`); qualifies `CalendarQueue`/`LadderQueue` `O(1)` by bounded bucket occupancy (`O(log K)` per bucket min-heap); qualifies `d`-ary heap sift-down `O(d log_d N)` and cache-line behavior; and explicitly distinguishes `HyperTime` same-time microstep cap (`Delta t = 0`) from general Zeno (`t_n = 1 - 2^{-n}, nu_n = 0`) and autonomous `QSS1` variation bound (`floor(L_i T / dq_i)`).
   - **`ch26` (lines 56, 85) & `tests/test_argesim_c19.py`:** `satz:III_4_c19r_invariants` computes exact continuous-injection moments via packet age `a ~ U[0, t]` (`E[X] = v_x t/2 = 4.32 m`, `sigma_y = sqrt(D_y t) = 0.657267 m`), contrasting `8.64 m` / `0.930 m` as instantaneous `t=0` pulse; RK4 SSP explanation verifies original Butcher `A, b >= 0` yet `(A(I + rA)^{-1})_{3,1} = -r/4 < 0` for all `r > 0` (stage absolute-monotonicity radius `0`); and `test_continuous_injection_moments_and_green_point_reference` verifies `M = 1,728,000.0`, `E[X] = 4.32`, `sigma_y = 0.6572670690061994`, and `c(5,0,10d) = 45021.6230988143`.
   - **`ch27` (line 35):** Explicitly notes `tau > 1/2` does not guarantee D2Q9-BGK post-collision positivity (`f_5 = f_7 = rho/2` gives `f_5^* = rho(1/2 - 17/(36*tau)) = -0.318693173*rho < 0` at `tau = 0.5768`) and distinguishes the continuous scalar transport `T_-` energy estimate.
   - **`appC` (lines 283, 351, 360):** Adds compact regular domain containment requirement (`g(t,z)=(1-t)z^2-z=0`, `z(t)=1/(1-t)` blowup example) for global DAE branch continuation; requires `p(t), x(t) in Omega` explicitly in `satz:appC_gronwall`, explains why closed sharp-tube bootstrap fails (`f(x)=2*sqrt(max(x-1,0))` on `[-1,1]` exiting via `x(t)=1+t^2`), requires strict inner buffer `\overline{B}_{\rho(t)+\varepsilon}(p(t)) \subset Omega` (or local uniqueness+continuation), and qualifies dual-trajectory hybrid resets by reset-map Lipschitz factor and reset defect.
   - **Verification Runs at `39cfa02` (`82de958`):** `python3 -m unittest tests.test_argesim_c19 tests.test_grand_revision_infra tests.test_pr106_codex_energy -v` -> **59/59 PASS** (`6.418s`); `python3 scripts/check_ascii.py` -> **PASS** (`2356` files); read-only `evaluate_all_gates(gates=["G-DID-01","G-DID-02","G-DID-04","G-DID-07"], dry_run=True)` -> **all PASS**.
