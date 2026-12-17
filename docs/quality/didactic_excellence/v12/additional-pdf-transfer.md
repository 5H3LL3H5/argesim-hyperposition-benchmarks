# Separate transfer register: additional project PDFs

Author inspection 2026-12-09; applies to the commit containing this file.
This register is separate from the unchanged 169 original source identities.
It covers the five physical pages listed below, not every page of these PDFs,
not an inventory or acceptance of unknown Drive files. Original bytes were
locally SHA-256 checked; `pdftotext -f 85 -l 87 -layout` and `-f 1 -l 2 -layout`
were used for page-bounded text inspection. No PDF build or layout acceptance.
Private source URLs and byte-verification receipt are supplied in the private
handoff. No original PDF, image, table layout, raw field or source code is copied.

| File/version | Bytes | SHA-256 |
| --- | ---: | --- |
| ARGESIM_Dortmund_Referenzsolver.pdf, Drive modified 2026-12-07T02:14:16.769Z | 10508819 | e32a664b4af734a6dfcc56a2254dda06edcfa5b11dd0169b8463a9434d07fd6c |
| ARGESIM_Band_III_Waermestab_Leseprobe_FNO.pdf, Drive modified 2026-12-06T09:02:47.060Z; page footer cb70150 | 125296 | 989c868f554e7b934a5d09fb333fb43221c998519e3c7bd25af047ea2093b7c7 |

| File / physical page | Idea and checked source evidence | Current book anchor | Decision | Rights and empirical limit |
| --- | --- | --- | --- | --- |
| Referenzsolver / 85 | Equal DOF probe: 15752 parent; 16240 each child (+488). Only 28/160 mantle faces have shorter wall-side height; unchanged piecewise-linear pressure trace space on the same triangles; computed pressures differ. | III.5 `subsec:III_5_dfg_dof_probe` | New independent prose; distinguish DOF from walltime and partial probe from full ring. | User-authorized project source; independent wording only. Underlying object/data rights NOT VERIFIED; no objects copied. Geometry/run claims are reported, not independently reproduced. |
| Referenzsolver / 86 | 34 common outputs through 1.650 s. Reported RMS error of mantle lift against the signed Dortmund reference series over these 34 outputs: 0.004658 / 0.003768 / 0.004714. Endpoint pressure contributions at 1.650 s: 0.009093 / 0.006085 / 0.009386; wall -19.1%, wake +1.2%. Wrong lift sign persists; wall drag error worsens. | III.5 `subsec:III_5_dfg_dof_probe` | New bounded comparison, separate from 59-output mirror test and 8-s criterion. | Same rights boundary; numerical summaries paraphrased, no original table/curves. No equal-runtime claim. Raw time series and evaluator missing. |
| Referenzsolver / 87 | Five converged FEAT3 steps through 0.050 s are a function test; larger-run nonlinear residual 8.61e-5 -> 2.84e7 despite exit 0. | III.5 `par:III_5_dfg_exitcode`; II.3 `subsec:II_3_frozen_system`; III.1 `subsec:III_1_dfg_evidenz` | New bridge from residual to admissible comparison. No FFL1 reproduction or new lift-cause claim. | Same rights boundary. Logs, frozen matrix and configuration NOT VERIFIED; reported observation only. |
| Waermestab/FNO / 1 | PINN for a specified problem, operator across profiles, hybrid start value with classical stopping; residual is not a global error certificate. | III.7 `ch:III_7`; III.8 `ch:III_8`; III.9 `subsec:III_9_hybrid` | Already represented; no reprint or second chapter. | User-authorized project source, inspected text only. Original layout/figures and cited third-party objects not transferred or cleared. |
| Waermestab/FNO / 2 | Analytic sine damping differs by mode; standard FNO learns weights and does not automatically enforce boundary values. | III.8 `ch:III_8` opening two-mode example and FNO explanation | Redundant with existing numeric example; retain existing text. | Same rights boundary; analytic reference illustration is not training evidence. No image or data copied. |

## Official protocol versus pilot report

The pilot contract remains attributed to SB physical p.55 (original matrix
SB-P055; original hash 900ae420819615184c2b154a2e2bb347a33af45cda838762b4d14a1c79c45d9d).
Its additional rest-start, 0..8 s and peak-profile facts are supported by the
independent review of d80138f; this author did not re-open SB itself.
The separately consulted [official 3D configuration](https://wwwold.mathematik.tu-dortmund.de/~featflow/en/benchmarks/cfdbenchmarking/flow/dfg_flow3d/dfg_flow3d_configuration.html)
confirms viscosity, no-slip walls, natural outlet and product inflow (Eq.3,
Um=2.25 m/s). It does not establish the pilot's discretization or acceptance.
The [official 2D-3 definition](https://wwwold.mathematik.tu-dortmund.de/~featflow/en/benchmarks/cfdbenchmarking/flow/dfg_benchmark3_re100.html)
separately supports the existing 2D geometry, zero start, sine inflow, natural
outlet and measurement window. Accessed 2026-12-09. No web images copied.

The synthetic circle exercise is an original mathematical control, not data
from either protocol. Its outward body normal gives pressure traction -p n:
p+ has negative lift; p- has positive lift. The independent quadrature test
checks both signs and doubled amplitude. Existing source-bound Z05 cycle
arithmetic remains in `subsec:III_5_dfg_zyklen`.
