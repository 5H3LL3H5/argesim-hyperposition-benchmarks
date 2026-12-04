# 8-Level Didactic Dependency Graph (Levels A-H)

Canonical learning-path graph covering all **34 chapters** across Band I (`I.1`..`I.10`),
Band II (`II.1`..`II.12`), and Band III (`III.1`..`III.12`), synchronized with
`book/canonical/` (**34/34** files on disk, **272/272** A-H statuses `verified`, **142** exercises `ex:*`, **20/20** `labs/`).
Machine-readable source: `docs/quality/grand_revision/didactic_graph.json`.

## 1. Eight-Level Didactic Structure (A-H)

| Level | Name | Mandatory Content | Status |
|---|---|---|---|
| **A** | Level A | Motivation & physical/engineering phenomenon + guiding question (Leitfrage) | verified (34/34) |
| **B** | Level B | Step-by-step mathematical derivation without handwaving | verified (34/34) |
| **C** | Level C | Geometric & physical intuition (multi-part vector diagrams) | verified (34/34) |
| **D** | Level D | Completely worked-out numerical example by hand (numbers, units, intermediate steps) | verified (34/34) |
| **E** | Level E | Solver algorithmics (pseudocode / structured algorithm boxes with edge cases) | verified (34/34) |
| **F** | Level F | Clean software implementation (Python reference + C/C++20 where memory/performance matters) | verified (34/34) |
| **G** | Level G | Executable numerical experiment & independent validation (traceable to code + seed + CSV/JSON) | verified (34/34) |
| **H** | Level H | Limits, typical pitfalls, Merksatz, comprehension questions, tiered exercises (Basic/Transfer/Research) + Appendix E solutions, method-selection rules | verified (34/34) |

## 2. Recurring Leitbeispiele (`LB-01`..`LB-09`)

| ID | System & Scope |
|---|---|
| `LB-01` | Feder-Masse-Daempfer (harmonic and damped mechanical oscillator) |
| `LB-02` | Elektrischer Schwingkreis (RC circuit and RLC+diode C21) |
| `LB-03` | Chemische Reaktionssysteme (lithium-cluster / stiff reaction kinetics C01) |
| `LB-04` | Mechanisches Pendel / Stiftpendel (nonlinear & constrained pendulum C07, C21) |
| `LB-05` | Kran mit pendelnder Last (sampled & optimal crane control C13) |
| `LB-06` | Stoss- und Kontaktprobleme (elastic collisions & hybrid transitions C12, C21) |
| `LB-07` | Waermeleitung & gekoppelte Diffusionssysteme (1D/2D heat, C19R, modal study) |
| `LB-08` | Kavitaetsstroemung (lid-driven cavity CP2: D2Q9, MOL, QSS3/4, Ghia) |
| `LB-09` | ARGESIM-Benchmarkfamilie (unified catalog C01-C22, CP1-CP2) |

## 3. Chapter Dependency Matrix (34 Chapters, Acyclic DAG)

Verified topological order (34 nodes): `I.1 -> I.2 -> I.3 -> I.4 -> I.5 -> I.6 -> I.7 -> I.8 -> I.9 -> I.10 -> II.1 -> II.2 -> II.6 -> II.3 -> II.5 -> II.4 -> II.11 -> II.7 -> II.8 -> II.9 -> II.10 -> II.12 -> III.1 -> III.2 -> III.3 -> III.4 -> III.5 -> III.7 -> III.10 -> III.6 -> III.8 -> III.9 -> III.11 -> III.12`

| Chapter | Canonical File | Prerequisites | Unlocks | Leitbeispiele | Linked Labs | Exercises | A-H |
|---|---|---|---|---|---|---|---|
| `I.1` | `book/canonical/band1/ch01_motivation_modellierung.tex` | - | I.2, I.3 | LB-01, LB-02, LB-09 | labs/core_bachelor, labs/qss_pruefung | ex:I_1_1, ex:I_1_2, ex:I_1_3, ex:I_1_4 | 8/8 verified |
| `I.2` | `book/canonical/band1/ch02_phaenomene_zu_modellen.tex` | I.1 | I.4 | LB-01, LB-02, LB-03, LB-04, LB-07 | labs/core_bachelor, labs/physik_residual | ex:I_2_1, ex:I_2_2, ex:I_2_3, ex:I_2_4 | 8/8 verified |
| `I.3` | `book/canonical/band1/ch03_mathematische_grundlagen.tex` | I.1 | I.4, I.5 | LB-01, LB-02, LB-07 | labs/bildpruefung, labs/core_bachelor | ex:I_3_1, ex:I_3_2, ex:I_3_3, ex:I_3_4 | 8/8 verified |
| `I.4` | `book/canonical/band1/ch04_dynamische_systeme_zustandsraum.tex` | I.2, I.3 | I.5, III.10 | LB-01, LB-02, LB-04 | labs/core_bachelor, labs/cp_dynamik | ex:I_4_1, ex:I_4_2, ex:I_4_3, ex:I_4_4 | 8/8 verified |
| `I.5` | `book/canonical/band1/ch05_ode_explizit.tex` | I.3, I.4 | I.6, I.7 | LB-01, LB-02, LB-04 | labs/core_bachelor | ex:I_5_1, ex:I_5_2, ex:I_5_3, ex:I_5_4 | 8/8 verified |
| `I.6` | `book/canonical/band1/ch06_rk_adaptiv.tex` | I.5 | I.7, I.9, II.2 | LB-01, LB-04, LB-06 | labs/core_bachelor | ex:I_6_1, ex:I_6_2, ex:I_6_3, ex:I_6_4 | 8/8 verified |
| `I.7` | `book/canonical/band1/ch07_stabilitaet_steifheit_implizit.tex` | I.5, I.6 | I.8, I.10, II.3, II.8 | LB-02, LB-03 | labs/core_bachelor, labs/revisionspruefung | ex:I_7_1, ex:I_7_2, ex:I_7_3, ex:I_7_4 | 8/8 verified |
| `I.8` | `book/canonical/band1/ch08_dae_zwangsbedingungen.tex` | I.7 | I.9, II.4, III.2, III.11 | LB-02, LB-04, LB-05 | labs/core_bachelor, labs/revisionspruefung | ex:I_8_1, ex:I_8_2, ex:I_8_3, ex:I_8_4 | 8/8 verified |
| `I.9` | `book/canonical/band1/ch09_hybride_systeme.tex` | I.6, I.8 | I.10, II.5 | LB-02, LB-04, LB-06 | labs/core_bachelor | ex:I_9_1, ex:I_9_2, ex:I_9_3, ex:I_9_4 | 8/8 verified |
| `I.10` | `book/canonical/band1/ch10_pde_mol_auswahl.tex` | I.7, I.9 | II.1, II.6, II.11, III.1, III.4 | LB-07, LB-08, LB-09 | labs/core_bachelor, labs/kavitaet_kleingitter, labs/pdes_partitionierung | ex:I_10_1, ex:I_10_2, ex:I_10_3, ex:I_10_4 | 8/8 verified |
| `II.1` | `book/canonical/band2/ch11_softwarearchitektur.tex` | I.10 | II.2, II.3, II.6, II.12 | LB-01, LB-09 | labs/core_bachelor, labs/revisionspruefung | ex:II_1_1, ex:II_1_2, ex:II_1_3, ex:II_1_4 | 8/8 verified |
| `II.2` | `book/canonical/band2/ch12_ode_solver_adaptiv.tex` | I.6, II.1 | II.3, II.5 | LB-01, LB-04 | labs/core_bachelor | ex:II_2_1, ex:II_2_2, ex:II_2_3, ex:II_2_4 | 8/8 verified |
| `II.3` | `book/canonical/band2/ch13_implizit_jacobi_linear.tex` | I.7, II.1, II.2 | II.4, II.11, III.10 | LB-02, LB-03, LB-07 | labs/core_bachelor | ex:II_3_1, ex:II_3_2, ex:II_3_3, ex:II_3_4 | 8/8 verified |
| `II.4` | `book/canonical/band2/ch14_dae_solver_zwangsbedingungen.tex` | I.8, II.3 | III.2 | LB-04, LB-05 | labs/core_bachelor, labs/revisionspruefung | ex:II_4_1, ex:II_4_2, ex:II_4_3, ex:II_4_4 | 8/8 verified |
| `II.5` | `book/canonical/band2/ch15_ereignislokalisierung_hybrid.tex` | I.9, II.2 | II.7, III.3 | LB-02, LB-06 | labs/core_bachelor | ex:II_5_1, ex:II_5_2, ex:II_5_3, ex:II_5_4 | 8/8 verified |
| `II.6` | `book/canonical/band2/ch16_des_devs_kopplung.tex` | I.10, II.1 | II.7, II.9, II.10, III.3 | LB-06, LB-09 | labs/revisionspruefung | ex:II_6_1, ex:II_6_2, ex:II_6_3, ex:II_6_4 | 8/8 verified |
| `II.7` | `book/canonical/band2/ch17_qss_hoeherer_ordnung.tex` | II.5, II.6 | II.8, II.9, III.5 | LB-01, LB-06, LB-07 | labs/qss_pruefung | ex:II_7_1, ex:II_7_2, ex:II_7_3, ex:II_7_4 | 8/8 verified |
| `II.8` | `book/canonical/band2/ch18_liqss_stiff_qss.tex` | I.7, II.7 | - | LB-02, LB-03, LB-07 | labs/messplanung, labs/qss_pruefung | ex:II_8_1, ex:II_8_2, ex:II_8_3, ex:II_8_4 | 8/8 verified |
| `II.9` | `book/canonical/band2/ch19_ereigniskalender_scheduler.tex` | II.6, II.7 | II.10, II.12, III.3 | LB-06, LB-09 | labs/qss_pruefung | ex:II_9_1, ex:II_9_2, ex:II_9_3, ex:II_9_4 | 8/8 verified |
| `II.10` | `book/canonical/band2/ch20_pdes_synchronisation.tex` | II.6, II.9 | II.12, III.6 | LB-07, LB-08, LB-09 | labs/pdes_partitionierung | ex:II_10_1, ex:II_10_2, ex:II_10_3, ex:II_10_4 | 8/8 verified |
| `II.11` | `book/canonical/band2/ch21_pde_lbm_solver.tex` | I.10, II.3 | II.12, III.4, III.5, III.8 | LB-07, LB-08 | labs/kavitaet_kleingitter, labs/kavitaet_vollgitter | ex:II_11_1, ex:II_11_2, ex:II_11_3, ex:II_11_4 | 8/8 verified |
| `II.12` | `book/canonical/band2/ch22_speicher_parallel_performance.tex` | II.1, II.9, II.10, II.11 | III.1, III.6 | LB-07, LB-08, LB-09 | labs/messplanung, labs/revisionspruefung | ex:II_12_1, ex:II_12_2, ex:II_12_3, ex:II_12_4 | 8/8 verified |
| `III.1` | `book/canonical/band3/ch23_methodik_vergleichsstudien.tex` | I.10, II.12 | III.2, III.3, III.4, III.5, III.7 | LB-09 | labs/bildpruefung, labs/messplanung, labs/revisionspruefung | ex:III_1_1, ex:III_1_2, ex:III_1_3, ex:III_1_4, ex:III_1_5 | 8/8 verified |
| `III.2` | `book/canonical/band3/ch24_argesim_klassische_systeme.tex` | I.8, II.4, III.1 | III.7, III.12 | LB-01, LB-02, LB-03, LB-04 | labs/qss_pruefung, labs/revisionspruefung | ex:III_2_1, ex:III_2_2, ex:III_2_3, ex:III_2_4, ex:III_2_5 | 8/8 verified |
| `III.3` | `book/canonical/band3/ch25_argesim_hybride_des_systeme.tex` | II.5, II.6, II.9, III.1 | III.12 | LB-06, LB-09 | labs/qss_pruefung, labs/transferatlas | ex:III_3_1, ex:III_3_2, ex:III_3_3, ex:III_3_4, ex:III_3_5 | 8/8 verified |
| `III.4` | `book/canonical/band3/ch26_waermeleitung_diffusion_c19r.tex` | I.10, II.11, III.1 | III.6, III.8, III.10 | LB-07 | labs/fno_benchmarks, labs/messplanung, labs/revisionspruefung | ex:III_4_1, ex:III_4_2, ex:III_4_3, ex:III_4_4, ex:III_4_5 | 8/8 verified |
| `III.5` | `book/canonical/band3/ch27_stroemung_kavitaet_cp2.tex` | II.7, II.11, III.1 | III.6, III.9 | LB-08 | labs/cp2_feldlabor, labs/cp2_genauigkeit, labs/cp2_operatoren, labs/kavitaet_verlauf, labs/kavitaet_vollgitter, labs/qss_pruefung | ex:III_5_1, ex:III_5_2, ex:III_5_3, ex:III_5_4, ex:III_5_5 | 8/8 verified |
| `III.6` | `book/canonical/band3/ch28_parallelisierungsstudien.tex` | II.10, II.12, III.4, III.5 | III.12 | LB-07, LB-08, LB-09 | labs/cp_dynamik, labs/pdes_partitionierung | ex:III_6_1, ex:III_6_2, ex:III_6_3, ex:III_6_4, ex:III_6_5 | 8/8 verified |
| `III.7` | `book/canonical/band3/ch29_sciml_grundlagen_c18.tex` | III.1, III.2 | III.8 | LB-01, LB-09 | labs/fno_benchmarks | ex:III_7_1, ex:III_7_2, ex:III_7_3, ex:III_7_4 | 8/8 verified |
| `III.8` | `book/canonical/band3/ch30_neural_operators.tex` | II.11, III.4, III.7 | III.9 | LB-07, LB-08 | labs/codano, labs/fno_benchmarks, labs/modaloperator, labs/operator_vergleich | ex:III_8_1, ex:III_8_2, ex:III_8_3, ex:III_8_4 | 8/8 verified |
| `III.9` | `book/canonical/band3/ch31_fehler_ood_uq_hybrid.tex` | III.5, III.8 | III.11, III.12 | LB-04, LB-07, LB-08 | labs/fno_transfer, labs/modaloperator, labs/physik_residual | ex:III_9_1, ex:III_9_2, ex:III_9_3, ex:III_9_4 | 8/8 verified |
| `III.10` | `book/canonical/band3/ch32_modellreduktion_zustandsschaetzung.tex` | I.4, II.3, III.4 | III.11 | LB-01, LB-05, LB-07 | labs/messplanung, labs/transferatlas | ex:III_10_1, ex:III_10_2, ex:III_10_3, ex:III_10_4 | 8/8 verified |
| `III.11` | `book/canonical/band3/ch33_mpc_kranregelung_c13.tex` | I.8, III.9, III.10 | III.12 | LB-05 | labs/core_bachelor, labs/revisionspruefung | ex:III_11_1, ex:III_11_2, ex:III_11_3, ex:III_11_4 | 8/8 verified |
| `III.12` | `book/canonical/band3/ch34_methodenwahl_forschungsfragen.tex` | III.2, III.3, III.6, III.9, III.11 | - | LB-01, LB-02, LB-03, LB-04, LB-05, LB-06, LB-07, LB-08, LB-09 | labs/transferatlas | ex:III_12_1, ex:III_12_2, ex:III_12_3, ex:III_12_4 | 8/8 verified |

## 4. Per-Chapter Levels A-H Specification

### I.1 -- Motivation und Bedeutung numerischer Simulation in Ingenieurwissenschaften und Informatik

- **Canonical source**: `book/canonical/band1/ch01_motivation_modellierung.tex`
- **Prerequisites**: None
- **Unlocks**: I.2, I.3
- **Leitbeispiele**: LB-01, LB-02, LB-09
- **ARGESIM benchmarks**: C01, C07, CP2
- **Linked labs**: labs/core_bachelor, labs/qss_pruefung
- **Linked exercises**: ex:I_1_1, ex:I_1_2, ex:I_1_3, ex:I_1_4

  - **Level A** (`verified`): Cooling, oscillation, and flow questions where analytical formulas fail; Leitfrage on why numerical simulation bridges theory and experiment.
  - **Level B** (`verified`): Dimensional check, dimensionless groups, and problem classification (ODE/DAE/PDE/DES/hybrid) from physical axioms.
  - **Level C** (`verified`): Causal block diagram and trajectory vs event timeline comparing continuous and discrete state evolution.
  - **Level D** (`verified`): Worked hand calculation of Newton cooling with 2 explicit Euler steps (dt=0.5 s) vs exact exponential.
  - **Level E** (`verified`): High-level simulation workflow algorithm: model -> discretization -> solver -> verification -> validation.
  - **Level F** (`verified`): Minimal Python reference script simulating Newton cooling and comparing against analytical solution.
  - **Level G** (`verified`): Reproducible baseline experiment logging step error and runtime to JSON/CSV with fixed seed.
  - **Level H** (`verified`): Pitfalls of treating solver output as truth; Merksatz on verification vs validation; 3 tiered exercises (Basic/Transfer/Research) in Appendix E.

### I.2 -- Von physikalischen Phaenomenen zu mathematischen Modellen (Bilanzgleichungen, Erhaltungssaetze, Leitbeispiele)

- **Canonical source**: `book/canonical/band1/ch02_phaenomene_zu_modellen.tex`
- **Prerequisites**: I.1
- **Unlocks**: I.4
- **Leitbeispiele**: LB-01, LB-02, LB-03, LB-04, LB-07
- **ARGESIM benchmarks**: C01, C03, C07, C19R
- **Linked labs**: labs/core_bachelor, labs/physik_residual
- **Linked exercises**: ex:I_2_1, ex:I_2_2, ex:I_2_3, ex:I_2_4

  - **Level A** (`verified`): Why mechanical, electrical, chemical, and thermal systems share universal balance laws.
  - **Level B** (`verified`): Step-by-step derivation of mass, momentum, charge, and energy balance equations with constitutive laws.
  - **Level C** (`verified`): Control-volume flux arrows, free-body diagram, and RC/RLC sign conventions.
  - **Level D** (`verified`): Worked hand derivation of spring-mass-damper parameters (m=2 kg, c=1.5 N*s/m, k=8 N/m) and RC time constant tau=R*C.
  - **Level E** (`verified`): Systematic modeling checklist algorithm: state variables, balances, constitutive laws, initial/boundary conditions.
  - **Level F** (`verified`): Pure-Python model parameterizers and stateless RHS functions for LB-01, LB-02, LB-03.
  - **Level G** (`verified`): Conservation-law residual check across time steps confirming energy/mass balance within tolerance.
  - **Level H** (`verified`): Unit mismatch and sign-error pitfalls; Merksatz on conservation laws; 3 tiered exercises in Appendix E.

### I.3 -- Mathematische Grundlagen des wissenschaftlichen Rechnens (Gleitkommaarithmetik, Kondition, Normen, Taylor, Nullstellen, Quadratur, lineare Algebra, Abtastung/Aliasing)

- **Canonical source**: `book/canonical/band1/ch03_mathematische_grundlagen.tex`
- **Prerequisites**: I.1
- **Unlocks**: I.4, I.5
- **Leitbeispiele**: LB-01, LB-02, LB-07
- **ARGESIM benchmarks**: C13, C19R
- **Linked labs**: labs/bildpruefung, labs/core_bachelor
- **Linked exercises**: ex:I_3_1, ex:I_3_2, ex:I_3_3, ex:I_3_4

  - **Level A** (`verified`): Why exact formulas fail numerically under catastrophic cancellation, ill-conditioning, or aliasing.
  - **Level B** (`verified`): IEEE-754 machine epsilon, condition number derivation, vector/matrix norms, Taylor remainder, Newton/Brent convergence, and Nyquist theorem.
  - **Level C** (`verified`): Geometric visualization of L1/L2/Linf norm unit balls, Taylor osculating parabolas, and aliasing of two sine waves.
  - **Level D** (`verified`): Hand calculation of catastrophic cancellation, 2 steps of Taylor approximation, and 3 iterations of bisection/secant root finding.
  - **Level E** (`verified`): Safeguarded Brent-Dekker root-bracketing algorithm and numerically stable norm/dot-product summation.
  - **Level F** (`verified`): Python IEEE-754 precision probe and safeguarded root bracketing implementation.
  - **Level G** (`verified`): Conditioning and aliasing verification experiment measuring roundoff vs truncation crossover.
  - **Level H** (`verified`): Pitfalls of naive finite differences and unbracketed Newton steps; Merksatz on condition vs stability; 3 tiered exercises.

### I.4 -- Dynamische Systeme und Zustandsraumdarstellung (Zustandsbegriff, Phasenraum, Linearisierung, Eigenwerte, Fluss)

- **Canonical source**: `book/canonical/band1/ch04_dynamische_systeme_zustandsraum.tex`
- **Prerequisites**: I.2, I.3
- **Unlocks**: I.5, III.10
- **Leitbeispiele**: LB-01, LB-02, LB-04
- **ARGESIM benchmarks**: C03, C07, C15
- **Linked labs**: labs/core_bachelor, labs/cp_dynamik
- **Linked exercises**: ex:I_4_1, ex:I_4_2, ex:I_4_3, ex:I_4_4

  - **Level A** (`verified`): How higher-order ODEs become first-order state-space flows revealing stability geometry.
  - **Level B** (`verified`): Reduction of n-th order ODEs to first-order systems, Jacobian linearization, eigenvalue/eigenvector solution, and phase-flow properties.
  - **Level C** (`verified`): Phase-portrait vector fields (node, saddle, spiral, center) for damped oscillator and nonlinear pendulum.
  - **Level D** (`verified`): Hand computation of 2x2 Jacobian eigenvalues and equilibrium classification for damped pendulum.
  - **Level E** (`verified`): Algorithm for converting n-th order ODEs to state-space form and computing linearized spectrum.
  - **Level F** (`verified`): Python state-space builder and phase-portrait sampling helper.
  - **Level G** (`verified`): Comparison of nonlinear vs linearized trajectories near equilibrium with quantified divergence radius.
  - **Level H** (`verified`): Pitfalls of trusting linearization far from equilibria; Merksatz on phase-space uniqueness; 3 tiered exercises.

### I.5 -- Gewoehnliche Differentialgleichungen (ODEs) und explizite Einschrittverfahren (Euler, Heun, klassisches RK4, Konsistenz, Konvergenz)

- **Canonical source**: `book/canonical/band1/ch05_ode_explizit.tex`
- **Prerequisites**: I.3, I.4
- **Unlocks**: I.6, I.7
- **Leitbeispiele**: LB-01, LB-02, LB-04
- **ARGESIM benchmarks**: C03, C15, CP1
- **Linked labs**: labs/core_bachelor
- **Linked exercises**: ex:I_5_1, ex:I_5_2, ex:I_5_3, ex:I_5_4

  - **Level A** (`verified`): Predicting future system states by stepping along tangent slopes -- and how local slopes accumulate global error.
  - **Level B** (`verified`): Rigorous derivation of local truncation error, consistency order p, Lipschitz stability, and Lax-style convergence proof for one-step methods.
  - **Level C** (`verified`): Slope-field geometry comparing Euler chord, Heun midpoint/trapezoid, and RK4 four-stage weighted average.
  - **Level D** (`verified`): Complete hand-worked 2-step calculation of Euler, Heun, and RK4 on y'=-2y, y(0)=1, h=0.25 with exact error table.
  - **Level E** (`verified`): Generic explicit Runge-Kutta Butcher-tableau stepper algorithm.
  - **Level F** (`verified`): Clean stdlib Python implementations of Euler, Heun, and RK4 with step/RHS counters.
  - **Level G** (`verified`): Empirical convergence-order verification experiment confirming slopes 1, 2, and 4 on log-log h-error plots.
  - **Level H** (`verified`): Pitfalls of judging accuracy from a single step size; Merksatz on local p+1 vs global p; 3 tiered exercises.

### I.6 -- Runge-Kutta-Verfahren, Fehleranalyse und adaptive Schrittweitensteuerung (eingebettete Paare BS3(2)/DP5(4), FSAL, Schrittweitenregler, Fehlerschranken)

- **Canonical source**: `book/canonical/band1/ch06_rk_adaptiv.tex`
- **Prerequisites**: I.5
- **Unlocks**: I.7, I.9, II.2
- **Leitbeispiele**: LB-01, LB-04, LB-06
- **ARGESIM benchmarks**: C03, C07, C12
- **Linked labs**: labs/core_bachelor
- **Linked exercises**: ex:I_6_1, ex:I_6_2, ex:I_6_3, ex:I_6_4

  - **Level A** (`verified`): Why fixed step sizes waste effort on smooth intervals or blow up near steep transients.
  - **Level B** (`verified`): Derivation of embedded RK pairs (BS3(2), Dormand-Prince 5(4)), local error estimator, PI step-size controller, and FSAL property.
  - **Level C** (`verified`): Diagram of step acceptance/rejection flow, error tolerance tube (atol + rtol*|y|), and cubic Hermite dense output.
  - **Level D** (`verified`): Hand calculation of one BS3(2) step, error norm computation, step rejection, and rescaled step size h_new.
  - **Level E** (`verified`): Complete adaptive RK algorithm with FSAL reuse, safety factors, min/max step bounds, and step-rejection loop.
  - **Level F** (`verified`): Python implementation of BS3(2) and DP5(4) matching argesim_benchmarks.solvers contracts.
  - **Level G** (`verified`): Work-precision comparison (fixed RK4 vs adaptive DP5(4)) on non-stiff oscillator and eccentric orbit.
  - **Level H** (`verified`): Pitfalls of rtol=0 or missing max-step guards; Merksatz on tolerance scaling; 3 tiered exercises.

### I.7 -- Stabilitaet, Steifigkeit und implizite Integrationsverfahren (A-/L-Stabilitaet, impliziter Euler, Radau IIA, ESDIRK, BDF, Newton-Iteration)

- **Canonical source**: `book/canonical/band1/ch07_stabilitaet_steifheit_implizit.tex`
- **Prerequisites**: I.5, I.6
- **Unlocks**: I.8, I.10, II.3, II.8
- **Leitbeispiele**: LB-02, LB-03
- **ARGESIM benchmarks**: C01, C05, C11
- **Linked labs**: labs/core_bachelor, labs/revisionspruefung
- **Linked exercises**: ex:I_7_1, ex:I_7_2, ex:I_7_3, ex:I_7_4

  - **Level A** (`verified`): Why fast decaying modes force tiny explicit steps even when the observable trajectory is smooth.
  - **Level B** (`verified`): Dahlquist test equation, stability function R(z), A-stability, L-stability, stiffness ratio, BDF/Radau IIA/ESDIRK equations, and Newton-Raphson solver.
  - **Level C** (`verified`): Complex-plane stability regions for explicit Euler, RK4, implicit Euler, trapezoidal rule, and Radau IIA.
  - **Level D** (`verified`): Hand calculation of explicit vs implicit Euler step on stiff 2-mode system (lambda=-1000, -1) and 2 Newton iterations.
  - **Level E** (`verified`): Implicit Newton-Krylov/LU step algorithm with Jacobian reuse and convergence criteria.
  - **Level F** (`verified`): Python reference implementations of implicit Euler, ESDIRK32, and Radau/BDF comparison hooks.
  - **Level G** (`verified`): Stiffness experiment on C01/C05 comparing RHS work and accuracy between RK45 and ESDIRK32/Radau.
  - **Level H** (`verified`): Pitfalls of A-stable-only trapezoidal ringing on high-stiffness modes; Merksatz on L-stability; 3 tiered exercises.

### I.8 -- Differential-algebraische Gleichungen (DAEs), mechanische Zwangsbedingungen und geometrische Integration (Index 1-3, Indexreduktion, Drift, RATTLE/Stoermer-Verlet/symplektische Verfahren)

- **Canonical source**: `book/canonical/band1/ch08_dae_zwangsbedingungen.tex`
- **Prerequisites**: I.7
- **Unlocks**: I.9, II.4, III.2, III.11
- **Leitbeispiele**: LB-02, LB-04, LB-05
- **ARGESIM benchmarks**: C07, C11, C13, C21
- **Linked labs**: labs/core_bachelor, labs/revisionspruefung
- **Linked exercises**: ex:I_8_1, ex:I_8_2, ex:I_8_3, ex:I_8_4

  - **Level A** (`verified`): Why algebraic constraints (pendulum rod length, diode laws, Kirchhoff loops) break standard explicit ODE solvers.
  - **Level B** (`verified`): Differential index 1-3 definition, hidden constraints via differentiation, constraint drift, Baumgarte stabilization, and symplectic Stoermer-Verlet/RATTLE derivation.
  - **Level C** (`verified`): Tangent projection vs constraint manifold drift diagram and symplectic phase-space area preservation.
  - **Level D** (`verified`): Hand differentiation of index-3 Cartesian pendulum down to index-1, plus 1 RATTLE step with Lagrange multiplier lambda.
  - **Level E** (`verified`): Consistent initialization, coordinate projection, and RATTLE constrained-integrator algorithm.
  - **Level F** (`verified`): Python reference implementations of projection DAE solver, RATTLE, and Stoermer-Verlet.
  - **Level G** (`verified`): Long-horizon energy and constraint-drift validation comparing RK45, Baumgarte, projection, and RATTLE on C07/pendulum.
  - **Level H** (`verified`): Pitfalls of naive index-3 discretization and non-symplectic long-term drift; Merksatz on invariants; 3 tiered exercises.

### I.9 -- Hybride dynamische Systeme, Ereignisse, Diskontinuitaeten und Zustandsuebergaenge (Nulldurchgaenge, Saltation, Zeno-Phaenomene, stueckweise glatte Systeme)

- **Canonical source**: `book/canonical/band1/ch09_hybride_systeme.tex`
- **Prerequisites**: I.6, I.8
- **Unlocks**: I.10, II.5
- **Leitbeispiele**: LB-02, LB-04, LB-06
- **ARGESIM benchmarks**: C03, C05, C07, C12, C21
- **Linked labs**: labs/core_bachelor
- **Linked exercises**: ex:I_9_1, ex:I_9_2, ex:I_9_3, ex:I_9_4

  - **Level A** (`verified`): When trajectories cross switching surfaces, collide, or hit stops, smooth integration order collapses.
  - **Level B** (`verified`): Zero-crossing event functions g(t,y)=0, even-multiplicity tangency vs sign change, saltation matrix, Filippov sliding modes, and Zeno accumulation.
  - **Level C** (`verified`): Geometric diagrams of sign-change bracketing, tangential touch miss, sliding mode on switching manifold, and Zeno geometric series.
  - **Level D** (`verified`): Hand calculation of bouncing-ball impact times, geometric Zeno limit T_inf, and saltation jump across impact.
  - **Level E** (`verified`): Event-locating hybrid loop algorithm combining adaptive integration, root bracketing, Brent search, and mode transition.
  - **Level F** (`verified`): Python hybrid event detector and mode-transition runtime matching C12/C21 contracts.
  - **Level G** (`verified`): Contact-time accuracy experiment comparing unlocated fixed steps vs safeguarded event location on C12/C21.
  - **Level H** (`verified`): Pitfalls of grazing/tangency misses and infinite Zeno loops; Merksatz on event isolation; 3 tiered exercises.

### I.10 -- Partielle Differentialgleichungen (PDEs), raeumliche Diskretisierung (FD/FV/Method of Lines), alternative Simulationsparadigmen (DES, CA, LBM, SciML im Ueberblick) und systematische Auswahl numerischer Loesungsverfahren

- **Canonical source**: `book/canonical/band1/ch10_pde_mol_auswahl.tex`
- **Prerequisites**: I.7, I.9
- **Unlocks**: II.1, II.6, II.11, III.1, III.4
- **Leitbeispiele**: LB-07, LB-08, LB-09
- **ARGESIM benchmarks**: C17R, C19R, CP1, CP2
- **Linked labs**: labs/core_bachelor, labs/kavitaet_kleingitter, labs/pdes_partitionierung
- **Linked exercises**: ex:I_10_1, ex:I_10_2, ex:I_10_3, ex:I_10_4

  - **Level A** (`verified`): Moving from lumped ODEs to spatially distributed fields and discrete-event/particle/learned paradigms.
  - **Level B** (`verified`): Finite-difference/finite-volume stencils, Method of Lines reduction to stiff ODEs, CFL condition, Von Neumann stability, and paradigm taxonomy (ODE/DAE/PDE/DES/CA/LBM/SciML).
  - **Level C** (`verified`): 1D/2D stencil geometry, CFL light-cone domain of dependence, and solver-selection decision tree.
  - **Level D** (`verified`): Hand computation of 5-point heat MOL matrix eigenvalues, explicit CFL limit dt <= dx^2/(2*alpha), and 1 Lax-Wendroff vs upwind step.
  - **Level E** (`verified`): Method-of-Lines assembly algorithm and systematic model-to-solver selection decision procedure.
  - **Level F** (`verified`): Python MOL heat/wave solver (argesim_benchmarks/pde.py) and paradigm selector prototype.
  - **Level G** (`verified`): Spatial/temporal convergence test against exact sine-mode solution plus upwind vs Lax-Wendroff conservation/dispersion check.
  - **Level H** (`verified`): Pitfalls of violating CFL or confusing spatial vs temporal error; Merksatz on systematic method choice; 3 tiered exercises.

### II.1 -- Architektur numerischer Simulationssoftware sowie Modell- und Solver-Schnittstellen (Separation of Concerns, zustandslose/zustandsbehaftete RHS-Vertraege, Event-Protokolle)

- **Canonical source**: `book/canonical/band2/ch11_softwarearchitektur.tex`
- **Prerequisites**: I.10
- **Unlocks**: II.2, II.3, II.6, II.12
- **Leitbeispiele**: LB-01, LB-09
- **ARGESIM benchmarks**: C01, C21, CP2
- **Linked labs**: labs/core_bachelor, labs/revisionspruefung
- **Linked exercises**: ex:II_1_1, ex:II_1_2, ex:II_1_3, ex:II_1_4

  - **Level A** (`verified`): Why coupling physics equations directly into solver loops causes untestable spaghetti code and hidden state bugs.
  - **Level B** (`verified`): Formal interface contracts: stateless vs stateful RHS, pure event indicators, solver state invariants, and deterministic RNG seeding.
  - **Level C** (`verified`): Layered architecture diagram separating models, solvers, kernels, experiments, and verification harnesses.
  - **Level D** (`verified`): Hand trace of contract violation when an RHS mutates hidden globals during rejected RK/Brent steps.
  - **Level E** (`verified`): Stateless RHS, residual, and event-protocol design specification with explicit error/status contracts.
  - **Level F** (`verified`): Python protocol/dataclass interfaces and C++20 rhs_vertrag.cpp contract reference.
  - **Level G** (`verified`): Contract-conformance test verifying step-rejection invariance and deterministic replay across Python and C++20.
  - **Level H** (`verified`): Pitfalls of mutable global state in RHS callbacks; Merksatz on Separation of Concerns; 3 tiered exercises.

### II.2 -- Implementierung klassischer ODE-Solver und adaptiver Integrationsalgorithmen (Schrittschleifen, FSAL, dichte Ausgabe, kubische Hermite-Interpolation, Schrittablehnung)

- **Canonical source**: `book/canonical/band2/ch12_ode_solver_adaptiv.tex`
- **Prerequisites**: I.6, II.1
- **Unlocks**: II.3, II.5
- **Leitbeispiele**: LB-01, LB-04
- **ARGESIM benchmarks**: C03, C15, CP1
- **Linked labs**: labs/core_bachelor
- **Linked exercises**: ex:II_2_1, ex:II_2_2, ex:II_2_3, ex:II_2_4

  - **Level A** (`verified`): How textbook Butcher tableaux turn into production-grade adaptive loops with dense output and zero wasted evaluations.
  - **Level B** (`verified`): Derivation of FSAL stage reuse, step-size ratio clamping, error-norm scaling, and cubic Hermite / Dormand-Prince continuous extensions.
  - **Level C** (`verified`): State-machine flowchart of step trial, rejection, FSAL handoff, and dense-output interpolation.
  - **Level D** (`verified`): Hand trace of 2 accepted + 1 rejected step with exact FSAL evaluation counts and cubic Hermite midpoint evaluation.
  - **Level E** (`verified`): Production adaptive ODE loop pseudocode with underflow/max-step safeguards and dense output.
  - **Level F** (`verified`): Python implementation in argesim_benchmarks/solvers/ matching SciPy/reference accuracy.
  - **Level G** (`verified`): Differential test comparing custom DP5(4)/BS3(2) dense output against analytical trajectories and SciPy RK45.
  - **Level H** (`verified`): Pitfalls of mutating state arrays in-place before step acceptance; Merksatz on FSAL invariants; 3 tiered exercises.

### II.3 -- Implementierung impliziter Solver, Jacobimatrizen und lineare Loeser (analytische/FD/AD-Jacobis, LU/Cholesky/Krylov, vereinfachtes Newton-Verfahren)

- **Canonical source**: `book/canonical/band2/ch13_implizit_jacobi_linear.tex`
- **Prerequisites**: I.7, II.1, II.2
- **Unlocks**: II.4, II.11, III.10
- **Leitbeispiele**: LB-02, LB-03, LB-07
- **ARGESIM benchmarks**: C01, C05, C19R
- **Linked labs**: labs/core_bachelor
- **Linked exercises**: ex:II_3_1, ex:II_3_2, ex:II_3_3, ex:II_3_4

  - **Level A** (`verified`): Why the cost of implicit solvers lives inside Jacobian assembly and linear system solves, not stage formulas.
  - **Level B** (`verified`): Derivation of modified/simplified Newton convergence, Jacobian reuse criteria, FD step perturbation sqrt(eps), banded LU, and GMRES/CG.
  - **Level C** (`verified`): Sparsity pattern diagrams (dense vs tridiagonal/banded MOL Jacobian) and Newton convergence-vs-cost trade-off.
  - **Level D** (`verified`): Hand calculation of 2x2 modified Newton iterations with frozen Jacobian and FD perturbation rounding balance.
  - **Level E** (`verified`): Adaptive implicit ESDIRK/BDF solver algorithm with Jacobian aging, linear solver dispatch, and Newton divergence fallback.
  - **Level F** (`verified`): Python reference implementation of ESDIRK32 and sparse/banded Jacobian helpers.
  - **Level G** (`verified`): Differential and scaling benchmark comparing analytic vs FD Jacobians and dense vs banded linear solves on 1D/2D MOL.
  - **Level H** (`verified`): Pitfalls of noisy finite-difference Jacobians near non-smooth RHS; Merksatz on Jacobian reuse; 3 tiered exercises.

### II.4 -- DAE-Solver, konsistente Initialisierung und Zwangsbedingungen (IDAS-Residualform, Projektionsverfahren, Stabilisierung nach Baumgarte)

- **Canonical source**: `book/canonical/band2/ch14_dae_solver_zwangsbedingungen.tex`
- **Prerequisites**: I.8, II.3
- **Unlocks**: III.2
- **Leitbeispiele**: LB-04, LB-05
- **ARGESIM benchmarks**: C11, C13, C21
- **Linked labs**: labs/core_bachelor, labs/revisionspruefung
- **Linked exercises**: ex:II_4_1, ex:II_4_2, ex:II_4_3, ex:II_4_4

  - **Level A** (`verified`): Solving general F(t, y, y') = 0 systems when algebraic variables cannot be eliminated symbolically.
  - **Level B** (`verified`): Derivation of BDF residual Newton matrix (dF/dy + alpha * dF/dy'), consistent initial-value Newton solve, projection, and Baumgarte parameter tuning.
  - **Level C** (`verified`): Constraint manifold geometry showing projection step, Baumgarte damping vector, and IDAS residual tangent plane.
  - **Level D** (`verified`): Hand calculation of consistent initial acceleration and multiplier for pendulum at angle theta_0=pi/4.
  - **Level E** (`verified`): Consistent initialization and manifold-projection DAE solver algorithm.
  - **Level F** (`verified`): Python implementation in argesim_benchmarks/solvers/dae.py (native projection/RATTLE + optional CasADi/IDAS adapter).
  - **Level G** (`verified`): Cross-verification between native projection/RATTLE/Radau and IDAS (when available) on C11/C13/C21 diode circuit.
  - **Level H** (`verified`): Pitfalls of inconsistent initial conditions causing Newton blowup at t=0; Merksatz on algebraic consistency; 3 tiered exercises.

### II.5 -- Ereignislokalisierung und hybride Solver (Vorzeichenwechsel, Brent-Suche, Maschinenaufloesung/EventBracket, Zustandssprung/Dimensionswechsel)

- **Canonical source**: `book/canonical/band2/ch15_ereignislokalisierung_hybrid.tex`
- **Prerequisites**: I.9, II.2
- **Unlocks**: II.7, III.3
- **Leitbeispiele**: LB-02, LB-06
- **ARGESIM benchmarks**: C03, C05, C07, C12, C21
- **Linked labs**: labs/core_bachelor
- **Linked exercises**: ex:II_5_1, ex:II_5_2, ex:II_5_3, ex:II_5_4

  - **Level A** (`verified`): Pinpointing event instants down to machine resolution without missing grazing contacts or hanging at floating-point boundaries.
  - **Level B** (`verified`): Bracketed root finding over dense-output polynomials, ULP-safe tolerance bounds, EventBracket ordering, and structural-dynamic state resizing.
  - **Level C** (`verified`): Bracket narrowing geometry (bisection vs inverse quadratic interpolation) and dense-output root curve.
  - **Level D** (`verified`): Hand trace of 3 Brent-Dekker steps and exact ULP boundary check preventing zero-width bracket collapse.
  - **Level E** (`verified`): Safeguarded EventBracket + Brent event-isolation algorithm handling multiple simultaneous events and mode switches.
  - **Level F** (`verified`): Python implementation of brentq / EventBracket / hybrid runtime (argesim_benchmarks/solvers/root.py, hybrid.py).
  - **Level G** (`verified`): Property-based and adversarial root-finding tests (near-tangent, high-curvature, ULP-scale brackets).
  - **Level H** (`verified`): Pitfalls of requesting event tolerance smaller than machine epsilon * |t|; Merksatz on bracketed ULP limits; 3 tiered exercises.

### II.6 -- Grundlagen ereignisdiskreter Simulation (DES), DEVS und hierarchische Modellkopplung (Zeitskalen, HyperTime/Superdense Time, Atomare & Gekoppelte DEVS, Kausalitaet)

- **Canonical source**: `book/canonical/band2/ch16_des_devs_kopplung.tex`
- **Prerequisites**: I.10, II.1
- **Unlocks**: II.7, II.9, II.10, III.3
- **Leitbeispiele**: LB-06, LB-09
- **ARGESIM benchmarks**: C02, C04, C06, C08, C10, C16, C20, C22
- **Linked labs**: labs/revisionspruefung
- **Linked exercises**: ex:II_6_1, ex:II_6_2, ex:II_6_3, ex:II_6_4

  - **Level A** (`verified`): How simultaneous discrete events at identical real timestamps require superdense time ordering to remain deterministic.
  - **Level B** (`verified`): Formal Classic/Parallel DEVS 7-tuple definition, HyperTime (t, k) lexicographic ordering, tie-breaking select/confluent functions, and closure under coupling.
  - **Level C** (`verified`): Hierarchical DEVS coordinator-simulator tree and HyperTime (t, microstep) timeline diagram.
  - **Level D** (`verified`): Hand trace of two coupled atomic DEVS models firing confluent transitions at t=1.0 across microsteps k=0, 1, 2.
  - **Level E** (`verified`): Parallel DEVS abstract simulator algorithm with HyperTime ordering and causal invariant checks.
  - **Level F** (`verified`): Python reference implementation in nsa_devs/hypertime.py and nsa_devs/scheduler.py.
  - **Level G** (`verified`): Determinism and causal-ordering property tests under permuted coupling registration order.
  - **Level H** (`verified`): Pitfalls of floating-point timestamp ties causing non-deterministic race conditions; Merksatz on Superdense Time; 3 tiered exercises.

### II.7 -- Quantized State Systems (QSS) und hoehere Ordnung (QSS1-QSS4, Hysterese, polynomielle Segmente, DEVS-Abbildung)

- **Canonical source**: `book/canonical/band2/ch17_qss_hoeherer_ordnung.tex`
- **Prerequisites**: II.5, II.6
- **Unlocks**: II.8, II.9, III.5
- **Leitbeispiele**: LB-01, LB-06, LB-07
- **ARGESIM benchmarks**: C03, C07, C12, C19R, CP2
- **Linked labs**: labs/qss_pruefung
- **Linked exercises**: ex:II_7_1, ex:II_7_2, ex:II_7_3, ex:II_7_4

  - **Level A** (`verified`): Discretizing state instead of time so inactive components sleep asynchronously without global step synchronization.
  - **Level B** (`verified`): Derivation of QSS1..QSS4 polynomial state/quantized representations, hysteresis requirement against chattering, and exact DEVS equivalence.
  - **Level C** (`verified`): Staircase/linear/quadratic/cubic quantized trajectories vs continuous solution and zero-crossing threshold parabolas.
  - **Level D** (`verified`): Hand calculation of 3 QSS1 and 2 QSS2 events for dy/dt = -y + 1 with quantum dQ=0.1, computing exact next-event times.
  - **Level E** (`verified`): Event-driven QSSk simulator algorithm: polynomial root scheduling, state update, derivative propagation, and event detection.
  - **Level F** (`verified`): Python QSS1-QSS4 implementations in argesim_benchmarks/solvers/qss.py and _polynomial.py.
  - **Level G** (`verified`): Convergence-order verification of QSS1..QSS4 (O(dQ), O(dQ^(1/2)), O(dQ^(1/3)), O(dQ^(1/4)) steps) and contact timing parity.
  - **Level H** (`verified`): Pitfalls of zero hysteresis causing illegitimate Zeno loops; Merksatz on asynchronous state quantization; 3 tiered exercises.

### II.8 -- Steife und spezialisierte QSS-Varianten: BQSS, CQSS, LIQSS, eLIQSS, CheQSS, mLIQSS und hybride QSS/BDF-Verfahren

- **Canonical source**: `book/canonical/band2/ch18_liqss_stiff_qss.tex`
- **Prerequisites**: I.7, II.7
- **Unlocks**: None
- **Leitbeispiele**: LB-02, LB-03, LB-07
- **ARGESIM benchmarks**: C01, C05, C11, C21
- **Linked labs**: labs/messplanung, labs/qss_pruefung
- **Linked exercises**: ex:II_8_1, ex:II_8_2, ex:II_8_3, ex:II_8_4

  - **Level A** (`verified`): Why explicit QSS oscillates violently on stiff feedback loops and how backward/linearly-implicit quantization cures it.
  - **Level B** (`verified`): Mathematical derivation of BQSS, CQSS (centered), LIQSS1-3 (future-state equilibrium check), mLIQSS (coupled pairs), eLIQSS, CheQSS, and QSS/BDF coupling.
  - **Level C** (`verified`): Phase/trajectory diagrams comparing QSS1 high-frequency chatter vs LIQSS1 equilibrium clamping and mLIQSS pair updates.
  - **Level D** (`verified`): Hand calculation of 2 LIQSS1 steps vs QSS1 on stiff coupled 2-state decay demonstrating elimination of oscillation.
  - **Level E** (`verified`): LIQSS/mLIQSS/hybrid-QSS-BDF event-update algorithm with self-coupling Jacobian signs and fallback guards.
  - **Level F** (`verified`): Python implementations in argesim_benchmarks/solvers/advanced_qss.py, backward_qss.py, mixed_qss.py.
  - **Level G** (`verified`): Stiff QSS benchmark replay across C01/C05/C07/C21 verifying accuracy, step counts, and absence of chatter.
  - **Level H** (`verified`): Pitfalls of assuming LIQSS1 handles strongly coupled oscillatory stiffness without mLIQSS; Merksatz on implicit quantization; 3 tiered exercises.

### II.9 -- Ereigniskalender und Schedulerarchitekturen (binaere Heaps, indizierte Heaps, d-aere Heaps, Calendar Queues, Ladder Queues, bucket-basierte und hierarchische Kalender, Versionierung/Lazy Cancellation)

- **Canonical source**: `book/canonical/band2/ch19_ereigniskalender_scheduler.tex`
- **Prerequisites**: II.6, II.7
- **Unlocks**: II.10, II.12, III.3
- **Leitbeispiele**: LB-06, LB-09
- **ARGESIM benchmarks**: C02, C04, C10, C20, C22, CP2
- **Linked labs**: labs/qss_pruefung
- **Linked exercises**: ex:II_9_1, ex:II_9_2, ex:II_9_3, ex:II_9_4

  - **Level A** (`verified`): Why O(N) or O(log N) priority queues become the dominant runtime bottleneck in large-scale DES and QSS simulations.
  - **Level B** (`verified`): Asymptotic and cache complexity analysis of binary heaps, indexed heaps (O(1) handle lookup + decrease-key), d-ary heaps, Calendar Queues, Ladder Queues, bucketed and hierarchical calendars, plus lazy cancellation versioning.
  - **Level C** (`verified`): Structural diagrams of indexed heap handle arrays, Calendar Queue bucket wrap-around, and Ladder Queue multi-rung spawning.
  - **Level D** (`verified`): Hand trace of enqueue, decrease-key/reschedule, and dequeue operations on a 6-element indexed binary heap and a 4-bucket Calendar Queue.
  - **Level E** (`verified`): Indexed d-ary heap, adaptive Calendar/Ladder Queue resize, and versioned lazy-cancellation algorithms.
  - **Level F** (`verified`): Python implementations in nsa_devs/calendars.py and C++20 benchmark kernel calendar_bench.cpp.
  - **Level G** (`verified`): Microbenchmark across hold-model distributions (exponential, bimodal, skewed QSS) measuring enqueue/pop latency and memory.
  - **Level H** (`verified`): Pitfalls of Calendar Queue bucket collapse on multimodal delays; Merksatz on handle invalidation vs versioning; 3 tiered exercises.

### II.10 -- Parallele und Verteilte Simulation (PDES) mit konservativer und optimistischer Synchronisation (Logische Prozesse, Lookahead, Nullnachrichten, Time Warp, GVT, Rollbacks, Kausalitaetsfehler)

- **Canonical source**: `book/canonical/band2/ch20_pdes_synchronisation.tex`
- **Prerequisites**: II.6, II.9
- **Unlocks**: II.12, III.6
- **Leitbeispiele**: LB-07, LB-08, LB-09
- **ARGESIM benchmarks**: C19R, CP1, CP2
- **Linked labs**: labs/pdes_partitionierung
- **Linked exercises**: ex:II_10_1, ex:II_10_2, ex:II_10_3, ex:II_10_4

  - **Level A** (`verified`): Why breaking a discrete-event simulation across multiple processes risks out-of-order causality violations.
  - **Level B** (`verified`): Lamport/Chandy-Misra-Bryant conservative null-message protocol, lookahead lower bounds, deadlock avoidance, Jefferson Time Warp optimistic rollbacks, anti-messages, and GVT fossil collection.
  - **Level C** (`verified`): Space-time diagrams of Logical Processes showing lookahead blocking, straggler message arrival, and anti-message rollback cascade.
  - **Level D** (`verified`): Hand trace of a 2-LP conservative null-message exchange and an optimistic Time Warp straggler rollback with state restoration.
  - **Level E** (`verified`): Conservative CMB LP loop and Optimistic Time Warp LP loop with GVT computation and fossil collection.
  - **Level F** (`verified`): Python PDES engine in nsa_devs/pdes.py and C++20 grouped QSS34 PDES implementation (gruppen_qss34.cpp).
  - **Level G** (`verified`): Causal-equivalence verification (serial vs conservative vs optimistic traces match bit-for-bit) and partition-overhead study on C19R/string.
  - **Level H** (`verified`): Pitfalls of zero-lookahead livelock and rollback thrashing; Merksatz on causal equivalence; 3 tiered exercises.

### II.11 -- PDE-Solver, raeumliche Datenstrukturen und Lattice-Boltzmann-Verfahren (D2Q9, BGK-Kollision, Streaming, Bounce-Back, Zou-He-Randbedingungen)

- **Canonical source**: `book/canonical/band2/ch21_pde_lbm_solver.tex`
- **Prerequisites**: I.10, II.3
- **Unlocks**: II.12, III.4, III.5, III.8
- **Leitbeispiele**: LB-07, LB-08
- **ARGESIM benchmarks**: C19R, CP1, CP2
- **Linked labs**: labs/kavitaet_kleingitter, labs/kavitaet_vollgitter
- **Linked exercises**: ex:II_11_1, ex:II_11_2, ex:II_11_3, ex:II_11_4

  - **Level A** (`verified`): How mesoscopic kinetic streaming and local collision recover Navier-Stokes fluid flow on simple Cartesian lattices.
  - **Level B** (`verified`): Discrete velocity set D2Q9, Maxwell-Boltzmann equilibrium f_i^eq, BGK relaxation tau -> kinematic viscosity nu = c_s^2*(tau - 1/2)*dt, half-way bounce-back, and Zou-He moving-lid closure.
  - **Level C** (`verified`): D2Q9 9-velocity stencil diagram, streaming swap arrows, and Zou-He unknown-population boundary balance.
  - **Level D** (`verified`): Hand calculation of D2Q9 equilibrium weights, macroscopic (rho, u_x, u_y), and 1 BGK collision + Zou-He lid node update.
  - **Level E** (`verified`): Two-step collide-and-stream LBM algorithm with bounce-back walls and Zou-He lid velocity boundary.
  - **Level F** (`verified`): Python reference in argesim_benchmarks/solvers/lbm.py and C++20 kernel cavity_d2q9.cpp.
  - **Level G** (`verified`): Conservation of mass (sum f_i), Poiseuille parabolic analytical channel validation, and Python vs C++20 parity check.
  - **Level H** (`verified`): Pitfalls of tau -> 0.5 instability and non-physical Mach number > 0.1 compressibility errors; Merksatz on acoustic scaling; 3 tiered exercises.

### II.12 -- Speicherarchitekturen (AoS/SoA, Cache-Lokalitaet), Parallelisierung/Vektorisierung (Strong/Weak Scaling, Speedup, negative Speedups, Amdahl/Gustafson, Karp-Flatt, False Sharing, NUMA), numerische Softwareverifikation und Performance Engineering

- **Canonical source**: `book/canonical/band2/ch22_speicher_parallel_performance.tex`
- **Prerequisites**: II.1, II.9, II.10, II.11
- **Unlocks**: III.1, III.6
- **Leitbeispiele**: LB-07, LB-08, LB-09
- **ARGESIM benchmarks**: C19R, CP1, CP2
- **Linked labs**: labs/messplanung, labs/revisionspruefung
- **Linked exercises**: ex:II_12_1, ex:II_12_2, ex:II_12_3, ex:II_12_4

  - **Level A** (`verified`): Why parallelizing a slow algorithm or using poor memory layout often produces negative speedups on real CPUs.
  - **Level B** (`verified`): AoS vs SoA cache-line utilization, roofline model, Amdahl's/Gustafson's laws, Karp-Flatt serial fraction e, false sharing, NUMA effects, and MMS/differential/property verification theory.
  - **Level C** (`verified`): Memory layout stride diagrams (AoS vs SoA), cache-line false-sharing illustration, and Amdahl vs Karp-Flatt diagnostic curves.
  - **Level D** (`verified`): Hand calculation of Speedup S(p), Efficiency E(p), and Karp-Flatt serial fraction e from measured 1-, 2-, 4-core timings.
  - **Level E** (`verified`): Rigorous benchmarking protocol (warmup, median/IQR, pinned BLAS threads, physical cores vs SMT separation) and MMS verification workflow.
  - **Level F** (`verified`): Python performance harness (argesim_benchmarks/performance.py, parallel.py) and C++20 AoS vs SoA LBM comparison.
  - **Level G** (`verified`): Measured scaling study on local 2-core / 4-SMT laptop separating physical cores (1, 2) from SMT (4) and documenting negative speedups.
  - **Level H** (`verified`): Pitfalls of comparing parallel speedups against unoptimized serial code or conflating SMT with physical cores; Merksatz on honest benchmarking; 3 tiered exercises.

### III.1 -- Wissenschaftliche Methodik numerischer Vergleichsstudien (Evidence Gates, Fairness, Arbeits-Fehler-Diagramme, Zielgenauigkeit, Reproduzierbarkeit)

- **Canonical source**: `book/canonical/band3/ch23_methodik_vergleichsstudien.tex`
- **Prerequisites**: I.10, II.12
- **Unlocks**: III.2, III.3, III.4, III.5, III.7
- **Leitbeispiele**: LB-09
- **ARGESIM benchmarks**: C01, C05, CP2
- **Linked labs**: labs/bildpruefung, labs/messplanung, labs/revisionspruefung
- **Linked exercises**: ex:III_1_1, ex:III_1_2, ex:III_1_3, ex:III_1_4, ex:III_1_5

  - **Level A** (`verified`): Why comparing solvers at arbitrary single step sizes or mismatched tolerances yields misleading rankings.
  - **Level B** (`verified`): Formal Evidence Gates (Cataloged -> Specified -> Implemented -> Validated -> Benchmark-Ready), work-precision Pareto fronts, and statistical experiment design.
  - **Level C** (`verified`): Work-precision Pareto diagram, performance profiles (Dolan-More), and traceability pipeline graph.
  - **Level D** (`verified`): Hand computation of Dolan-More performance ratio tau and Pareto dominance check over 5 solver configurations.
  - **Level E** (`verified`): Reproducible benchmark runner algorithm emitting TraceabilityManifest JSON with SHA-256 and seed locking.
  - **Level F** (`verified`): Python runner and traceability pipeline (argesim_benchmarks/runner.py, verify_traceability.py).
  - **Level G** (`verified`): Controlled work-precision and Dolan-More profile generation from verified QSS/ODE runs.
  - **Level H** (`verified`): Pitfalls of cherry-picking tuning parameters or leaking test data into calibration; Merksatz on fair work-precision comparison; 3 tiered exercises.

### III.2 -- Das ARGESIM-Benchmark-Framework im Ueberblick und klassische mechanische/elektrische/steife/chemisch-biologische Systeme (C01, C03, C05, C07, C11, C12, C15, C17R, C21)

- **Canonical source**: `book/canonical/band3/ch24_argesim_klassische_systeme.tex`
- **Prerequisites**: I.8, II.4, III.1
- **Unlocks**: III.7, III.12
- **Leitbeispiele**: LB-01, LB-02, LB-03, LB-04
- **ARGESIM benchmarks**: C01, C03, C05, C07, C11, C12, C15, C17R, C21
- **Linked labs**: labs/qss_pruefung, labs/revisionspruefung
- **Linked exercises**: ex:III_2_1, ex:III_2_2, ex:III_2_3, ex:III_2_4, ex:III_2_5

  - **Level A** (`verified`): Benchmarking continuous, stiff, DAE, and biological models on standardized ARGESIM tasks with exact acceptance tolerances.
  - **Level B** (`verified`): Mathematical formulation and invariants of C01 (lithium cluster), C03 (Class-E), C05 (two-state), C07 (pendulum), C11 (SCARA), C15 (clearance), C17R (SIR CA/ODE), C21 (RLC diode).
  - **Level C** (`verified`): Multi-benchmark phase/response overview and solver-family suitability map.
  - **Level D** (`verified`): Hand verification of C01 conservation sum and C05 eigenvalue stiffness ratio.
  - **Level E** (`verified`): Unified ARGESIM task-execution and observable-extraction workflow.
  - **Level F** (`verified`): Modular model implementations in argesim_benchmarks/models/.
  - **Level G** (`verified`): Differential verification of C01-C21 observables across explicit, implicit, and stiff-QSS solvers.
  - **Level H** (`verified`): Pitfalls of overlooking hidden DAE constraints in C11/C21; Merksatz on multi-solver cross-checks; 3 tiered exercises.

### III.3 -- Ereignisdiskrete, hybride und geregelte Anwendungssysteme (C02, C04, C06, C08, C09, C10, C14, C16, C20, C22)

- **Canonical source**: `book/canonical/band3/ch25_argesim_hybride_des_systeme.tex`
- **Prerequisites**: II.5, II.6, II.9, III.1
- **Unlocks**: III.12
- **Leitbeispiele**: LB-06, LB-09
- **ARGESIM benchmarks**: C02, C04, C06, C08, C09, C10, C14, C16, C20, C22
- **Linked labs**: labs/qss_pruefung, labs/transferatlas
- **Linked exercises**: ex:III_3_1, ex:III_3_2, ex:III_3_3, ex:III_3_4, ex:III_3_5

  - **Level A** (`verified`): How queueing policies, deadlock-prone concurrency, sampled controllers, and stochastic routing challenge DES and hybrid simulators.
  - **Level B** (`verified`): Mathematical models of C02/C20 manufacturing, C04/C10 Dining Philosophers, C06/C08 stochastic services, C09 fuzzy two-tank, C14 supply chain, C16 agent dynamics, C22 queueing.
  - **Level C** (`verified`): Dining Philosophers cyclic resource-wait graph, C22 jockeying/reneging queue diagrams, and C09 sampled fuzzy control loop.
  - **Level D** (`verified`): Hand trace of C04/C10 resource deadlock vs ordered-fork prevention and C22 jockeying threshold calculation.
  - **Level E** (`verified`): Deterministic seeded DES replication and confidence-interval estimator algorithm.
  - **Level F** (`verified`): Python DES/hybrid models using nsa_devs scheduler and calendar abstractions.
  - **Level G** (`verified`): Replication convergence, Little's Law conservation check, and C09/C10 regression verification.
  - **Level H** (`verified`): Pitfalls of biased initial transient without warmup discard in steady-state DES; Merksatz on paired replication seeds; 3 tiered exercises.

### III.4 -- Waermeleitung, Advektion-Diffusion und Grundwassertransport (C19R, gekoppelte Diffusionssysteme, Gitterverfeinerung, lokale vs. integrale Observablen)

- **Canonical source**: `book/canonical/band3/ch26_waermeleitung_diffusion_c19r.tex`
- **Prerequisites**: I.10, II.11, III.1
- **Unlocks**: III.6, III.8, III.10
- **Leitbeispiele**: LB-07
- **ARGESIM benchmarks**: C19R, CP1
- **Linked labs**: labs/fno_benchmarks, labs/messplanung, labs/revisionspruefung
- **Linked exercises**: ex:III_4_1, ex:III_4_2, ex:III_4_3, ex:III_4_4, ex:III_4_5

  - **Level A** (`verified`): Why integral conservation looks healthy even when local concentration peaks near wells or fronts suffer severe numerical error.
  - **Level B** (`verified`): 2D advection-dispersion groundwater PDE (C19R), source/well bilinear interpolation weights, and coupled diffusion modal decomposition.
  - **Level C** (`verified`): Groundwater plume contour maps, well-cell bilinear stencil weights, and local vs integral error comparison.
  - **Level D** (`verified`): Hand calculation of 2D Peclet number Pe = v*dx/D and bilinear well extraction weights on a 3x3 patch.
  - **Level E** (`verified`): Grid-refinement convergence study algorithm separating local well observables from domain-integral mass balance.
  - **Level F** (`verified`): Python C19R solver and modal-diffusion simulator.
  - **Level G** (`verified`): Spatial grid-refinement experiment (coarse to fine) measuring Peclet oscillations and local well concentration convergence.
  - **Level H** (`verified`): Pitfalls of Peclet > 2 central-difference dispersion ringing; Merksatz on local vs integral observables; 3 tiered exercises.

### III.5 -- Stroemungssimulation und Lid-Driven-Cavity als umfassende Vergleichsstudie (CP2: D2Q9, DOP853, QSS3/4, Ghia-Referenzen, Anlaufverlauf)

- **Canonical source**: `book/canonical/band3/ch27_stroemung_kavitaet_cp2.tex`
- **Prerequisites**: II.7, II.11, III.1
- **Unlocks**: III.6, III.9
- **Leitbeispiele**: LB-08
- **ARGESIM benchmarks**: CP2
- **Linked labs**: labs/cp2_feldlabor, labs/cp2_genauigkeit, labs/cp2_operatoren, labs/kavitaet_verlauf, labs/kavitaet_vollgitter, labs/qss_pruefung
- **Linked exercises**: ex:III_5_1, ex:III_5_2, ex:III_5_3, ex:III_5_4, ex:III_5_5

  - **Level A** (`verified`): Comparing LBM (D2Q9), high-order adaptive ODE (DOP853), and asynchronous QSS3/4 on the same Re=100/1000 lid-driven cavity benchmark.
  - **Level B** (`verified`): Vorticity-streamfunction / Navier-Stokes formulation, LBM-to-physical Reynolds scaling, startup transient dynamics, and Ghia centerline benchmark definitions.
  - **Level C** (`verified`): Lid-driven cavity streamlines, primary/secondary corner vortices, and Ghia centerline u(y)/v(x) profiles.
  - **Level D** (`verified`): Hand calculation of physical viscosity nu, relaxation parameter tau, and Mach number for N=65, Re=100, U_lid=0.05.
  - **Level E** (`verified`): Multi-grid startup comparison protocol aligning physical time snapshots across D2Q9, DOP853, and QSS3/4.
  - **Level F** (`verified`): Python and C++20 CP2 solvers (cavity_d2q9.cpp, gruppen_qss34.cpp, argesim_benchmarks/models/cp2_parallel_suite.py).
  - **Level G** (`verified`): Quantitative centerline comparison against Ghia (1982) at Re=100 and Re=1000 across grid sizes 17^2..129^2.
  - **Level H** (`verified`): Pitfalls of comparing unconverged startup transients to steady-state Ghia tables; Merksatz on grid-converged validation; 3 tiered exercises.

### III.6 -- Parallelisierungsstudien fuer ODE/PDE, QSS, PDES und LBM (CP1, CP2: Threads vs. MPI, Partitionierung, Ereignisdichte, Skalierungslimits)

- **Canonical source**: `book/canonical/band3/ch28_parallelisierungsstudien.tex`
- **Prerequisites**: II.10, II.12, III.4, III.5
- **Unlocks**: III.12
- **Leitbeispiele**: LB-07, LB-08, LB-09
- **ARGESIM benchmarks**: C19R, CP1, CP2
- **Linked labs**: labs/cp_dynamik, labs/pdes_partitionierung
- **Linked exercises**: ex:III_6_1, ex:III_6_2, ex:III_6_3, ex:III_6_4, ex:III_6_5

  - **Level A** (`verified`): When parallelization delivers near-linear speedup (LBM/Monte Carlo) vs when synchronization and event density cause severe slowdowns (fine-grained QSS/PDES).
  - **Level B** (`verified`): Communication-to-computation ratio, halo exchange cost, event-horizon lookahead bounds, and Karp-Flatt breakdown for CP1 and CP2.
  - **Level C** (`verified`): Strong/weak scaling curves, Karp-Flatt serial fraction plots, and spatial partition heatmaps for C19R/CP2.
  - **Level D** (`verified`): Hand calculation of halo-to-interior communication ratio for 2D grid partition of 64x64 across 2 and 4 workers.
  - **Level E** (`verified`): Physical-core vs SMT scaling experiment harness with strict serial baseline pinning.
  - **Level F** (`verified`): Python multiprocessing/thread runners and C++20 OpenMP/grouped PDES kernels.
  - **Level G** (`verified`): Controlled scaling experiments on local 2-core/4-SMT hardware (N_workers=1,2 vs 4) documenting both positive speedups and negative slowdowns.
  - **Level H** (`verified`): Pitfalls of hidden oversubscription (OMP+MPI/BLAS); Merksatz on event granularity vs communication cost; 3 tiered exercises.

### III.7 -- Grundlagen des Scientific Machine Learning und Neural Networks vs. klassische Systemidentifikation (C18: ARX, statische/rekurrente Netze, induktive Bias-Formen)

- **Canonical source**: `book/canonical/band3/ch29_sciml_grundlagen_c18.tex`
- **Prerequisites**: III.1, III.2
- **Unlocks**: III.8
- **Leitbeispiele**: LB-01, LB-09
- **ARGESIM benchmarks**: C15, C18
- **Linked labs**: labs/fno_benchmarks
- **Linked exercises**: ex:III_7_1, ex:III_7_2, ex:III_7_3, ex:III_7_4

  - **Level A** (`verified`): When black-box neural networks beat or lose to classical linear/nonlinear system identification on dynamical data.
  - **Level B** (`verified`): ARX/ARMAX linear least-squares derivation, static MLP vs recurrent/state-space neural networks, backpropagation through time, and inductive biases.
  - **Level C** (`verified`): ARX tap-delay vs RNN unrolled graph and bias-variance / data-efficiency schematic.
  - **Level D** (`verified`): Hand calculation of 2x2 normal-equation ARX parameter fit on 4 time samples and 1-step MLP forward/backward pass.
  - **Level E** (`verified`): Leakage-free train/val/test trajectory splitting and autoregressive rollout evaluation algorithm.
  - **Level F** (`verified`): Python/PyTorch ARX, MLP, and RNN identification implementations in argesim_benchmarks/models/c18_* and solvers/sciml/.
  - **Level G** (`verified`): C18 benchmark comparison (ARX vs static ANN vs recurrent ANN) reporting training cost, parameter count, and rollout error.
  - **Level H** (`verified`): Pitfalls of one-step teacher-forced MSE hiding catastrophic rollout divergence; Merksatz on classical baselines first; 3 tiered exercises.

### III.8 -- Neural Operators im Vergleich (FNO, TFNO, SFNO, UNO, UQNO, FNOGNO, GINO, Local Neural Operators, CoDA-NO, physikstrukturierte & modale Operatoren)

- **Canonical source**: `book/canonical/band3/ch30_neural_operators.tex`
- **Prerequisites**: II.11, III.4, III.7
- **Unlocks**: III.9
- **Leitbeispiele**: LB-07, LB-08
- **ARGESIM benchmarks**: C19R, CP1, CP2
- **Linked labs**: labs/codano, labs/fno_benchmarks, labs/modaloperator, labs/operator_vergleich
- **Linked exercises**: ex:III_8_1, ex:III_8_2, ex:III_8_3, ex:III_8_4

  - **Level A** (`verified`): Learning resolution-invariant solution operators mapping initial/boundary conditions or parameters directly to PDE fields.
  - **Level B** (`verified`): Operator learning between Banach/Hilbert spaces, Fourier integral kernel, Tucker-factorized TFNO, spherical harmonics SFNO, U-shaped UNO, quantile UQNO, graph/geometry FNOGNO/GINO, LocalNO, CoDA-NO, and modal/physics-structured operators.
  - **Level C** (`verified`): Architectural block diagrams comparing spectral Fourier layers, U-Net multi-scale skip paths, graph-to-grid projection, and modal projections.
  - **Level D** (`verified`): Hand calculation of 1D 4-point DFT, mode truncation (k_max=1), complex weight multiplication, and inverse DFT.
  - **Level E** (`verified`): Unified operator training, checkpointing, parameter-count/FLOPs accounting, and resolution-transfer evaluation pipeline.
  - **Level F** (`verified`): Pure-PyTorch + neuralop implementations in argesim_benchmarks/solvers/sciml/ covering all 10 operator families.
  - **Level G** (`verified`): Controlled comparative study on 1D/2D diffusion, Burgers/wave, and cavity fields measuring accuracy, training time, and inference speed.
  - **Level H** (`verified`): Pitfalls of high-frequency Gibbs truncation in low-mode FNO and unfair capacity comparisons; Merksatz on inductive bias; 3 tiered exercises.

### III.9 -- Fehlerakkumulation, Generalisierung, Langzeitstabilitaet, Out-of-Distribution (OOD), Uncertainty Quantification (UQ) und hybride klassische/lernbare Solver (lernbare Korrekturen, fehlergesicherte Rueckkopplung/Ueberblendung)

- **Canonical source**: `book/canonical/band3/ch31_fehler_ood_uq_hybrid.tex`
- **Prerequisites**: III.5, III.8
- **Unlocks**: III.11, III.12
- **Leitbeispiele**: LB-04, LB-07, LB-08
- **ARGESIM benchmarks**: C07, C19R, CP2
- **Linked labs**: labs/fno_transfer, labs/modaloperator, labs/physik_residual
- **Linked exercises**: ex:III_9_1, ex:III_9_2, ex:III_9_3, ex:III_9_4

  - **Level A** (`verified`): Why trained neural operators drift or blow up during long autoregressive rollouts or OOD parameter shifts -- and how physics-guarded hybrids recover reliability.
  - **Level B** (`verified`): Autoregressive error growth, OOD generalization bounds, conformal/quantile UQ (UQNO), residual-correction hybrids, and safeguarded fallback/blending conditions.
  - **Level C** (`verified`): Rollout error divergence curves, UQ prediction bands, and closed-loop hybrid fallback state-machine diagram.
  - **Level D** (`verified`): Hand calculation of conformal quantile residual calibration and smooth blending weight alpha(r) from physics residual norm r.
  - **Level E** (`verified`): Error-guarded hybrid solver loop monitoring PDE/conservation residual and switching/blending cleanly to classical D2Q9/ODE solver.
  - **Level F** (`verified`): Python/PyTorch UQNO calibration and hybrid solver wrapper in argesim_benchmarks/solvers/sciml/.
  - **Level G** (`verified`): Negative-result & OOD stress tests (Reynolds shift, unseen pluck location, multi-step rollout) showing both failure modes and hybrid recovery.
  - **Level H** (`verified`): Pitfalls of extrapolating neural surrogates outside training distribution without a residual monitor; Merksatz on hybrid fallback; 3 tiered exercises.

### III.10 -- Modellreduktion (POD, Galerkin-Projektion, modale Darstellungen) und Zustandsschaetzung / Beobachtbarkeit (Luenberger-Beobachter, Kalman-Filter)

- **Canonical source**: `book/canonical/band3/ch32_modellreduktion_zustandsschaetzung.tex`
- **Prerequisites**: I.4, II.3, III.4
- **Unlocks**: III.11
- **Leitbeispiele**: LB-01, LB-05, LB-07
- **ARGESIM benchmarks**: C13, C15, C19R, CP2
- **Linked labs**: labs/messplanung, labs/transferatlas
- **Linked exercises**: ex:III_10_1, ex:III_10_2, ex:III_10_3, ex:III_10_4

  - **Level A** (`verified`): Compressing thousand-dimensional PDEs into low-order modal models and reconstructing unmeasured states from noisy sensors.
  - **Level B** (`verified`): SVD/POD basis optimality theorem, Galerkin projection onto reduced subspaces, observability rank test, Luenberger pole placement, and discrete/extended Kalman filter derivation.
  - **Level C** (`verified`): Singular-value decay spectrum, POD spatial modes, and Kalman predict-update covariance ellipsoid diagram.
  - **Level D** (`verified`): Hand calculation of 2x2 observability matrix rank, Luenberger gain L, and 2 predict-update cycles of a scalar Kalman filter.
  - **Level E** (`verified`): Snapshot POD-Galerkin builder and numerically stable Joseph-form Kalman filter algorithm.
  - **Level F** (`verified`): Python implementations in argesim_benchmarks/solvers/control/ (pod.py, observers.py).
  - **Level G** (`verified`): Reconstruction error vs mode count r and noisy sensor state-estimation validation against exact ground truth.
  - **Level H** (`verified`): Pitfalls of naive POD on advection-dominated moving fronts and non-symmetric covariance drift without Joseph update; Merksatz on observability; 3 tiered exercises.

### III.11 -- Model Predictive Control (MPC), Stoergroessenschaetzung/-regelung, Offset-free MPC, Neural Operators als Praediktionsmodelle sowie Kranregelung und Lastpendeldaempfung (C13)

- **Canonical source**: `book/canonical/band3/ch33_mpc_kranregelung_c13.tex`
- **Prerequisites**: I.8, III.9, III.10
- **Unlocks**: III.12
- **Leitbeispiele**: LB-05
- **ARGESIM benchmarks**: C09, C13
- **Linked labs**: labs/core_bachelor, labs/revisionspruefung
- **Linked exercises**: ex:III_11_1, ex:III_11_2, ex:III_11_3, ex:III_11_4

  - **Level A** (`verified`): Steering a gantry crane to its target rapidly without residual load swing while respecting trolley/cable limits and unknown wind disturbances.
  - **Level B** (`verified`): Linear/nonlinear receding-horizon QP formulation, actuator/state box constraints, disturbance-augmented offset-free MPC, Kalman-based disturbance observer, and surrogate-operator MPC.
  - **Level C** (`verified`): Receding-horizon prediction window diagram, crane geometry (x, theta, rope length), and constraint-envelope trajectory.
  - **Level D** (`verified`): Hand calculation of 2-step unconstrained vs constrained LQR/MPC control move on linearized crane state.
  - **Level E** (`verified`): Offset-free MPC closed-loop algorithm: state+disturbance Kalman update -> constrained QP solve -> first-move apply -> plant step.
  - **Level F** (`verified`): Python implementations in argesim_benchmarks/solvers/control/mpc.py and crane C13 benchmark runner.
  - **Level G** (`verified`): Closed-loop stability, actuator saturation, disturbance rejection, and Neural-Operator-vs-physics MPC trade-off experiments on C13.
  - **Level H** (`verified`): Pitfalls of terminal instability without terminal cost/constraint or unmodeled plant-model mismatch without disturbance augmentation; Merksatz on offset-free MPC; 3 tiered exercises.

### III.12 -- Systematische Methodenwahl, Synthese der Leitbeispiele, Grenzen gegenwaertiger Methoden und offene Forschungsfragen

- **Canonical source**: `book/canonical/band3/ch34_methodenwahl_forschungsfragen.tex`
- **Prerequisites**: III.2, III.3, III.6, III.9, III.11
- **Unlocks**: None
- **Leitbeispiele**: LB-01, LB-02, LB-03, LB-04, LB-05, LB-06, LB-07, LB-08, LB-09
- **ARGESIM benchmarks**: C01, C05, C07, C12, C13, C18, C19R, C21, CP1, CP2
- **Linked labs**: labs/transferatlas
- **Linked exercises**: ex:III_12_1, ex:III_12_2, ex:III_12_3, ex:III_12_4

  - **Level A** (`verified`): Bringing all three volumes together into a unified engineering decision framework and honest frontier map.
  - **Level B** (`verified`): Cross-paradigm decision matrix mapping mathematical structure (stiffness, index, events, conservation, dimension, data availability) to solver selection.
  - **Level C** (`verified`): Grand synthesis map threading all 9 Leitbeispiele across Band I-III and Pareto frontier of classical vs parallel vs hybrid-SciML methods.
  - **Level D** (`verified`): Worked end-to-end case-study selection walkthrough choosing solvers for 3 unseen industrial problem specifications.
  - **Level E** (`verified`): Systematic 7-step verification-first simulation engineering protocol.
  - **Level F** (`verified`): Unified repository navigation guide linking canonical chapters, labs, solvers, quality gates, and traceability manifests.
  - **Level G** (`verified`): Cross-volume traceability audit confirming every key numerical claim maps to an executable gate/manifest.
  - **Level H** (`verified`): Open research questions (high-index hybrid DAE-QSS, long-horizon OOD operator guarantees, PDES lookahead discovery); final Merksatz; 3 synthesis exercises.
