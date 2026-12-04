# Exercises for Lab `pdes_partitionierung` (II.10, II.12, III.6)

## Tier 1: Bachelor Foundation
1. Inspect `model.py` and `config/lab_config.json` and identify the primary state variables,
   governing equations, and stopping tolerances.
2. Run `python3 evaluate.py` inside `labs/pdes_partitionierung/` and verify that all `results/SHA256SUMS`
   checksums and unit tests pass deterministically.

## Tier 2: Transfer & Sensitivity Analysis
1. Modify a physical or numerical parameter (such as step size, quantum, grid size, or
   regularization) in a temporary copy of `config/lab_config.json` and measure how
   accuracy and work counters respond.
2. Compare the baseline method in `experiments/` against an independent reference solver
   from `argesim_benchmarks` or `nsa_devs` and explain any discrepancy.

## Tier 3: Research Extension
1. Design an out-of-distribution (OOD) or scaling stress test for `pdes_partitionierung` that exposes
   the mathematical or hardware stability boundary discussed in section `II.10, II.12, III.6`.
2. Document the observed failure mode or scaling limit (e.g., Karp-Flatt fraction, step
   rejection, stiffness barrier, or extrapolation error) with a reproducible script.
