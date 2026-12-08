# Related work and novelty boundary

2026-12-07. Preliminary literature review; not a systematic novelty or patent search.

- Classical FV-LBM coupling: https://www.sciencedirect.com/science/article/abs/pii/S0017931014008710 (issue #135).
- Pawar, Ahmed, San, Interface learning in fluid dynamics: https://arxiv.org/abs/2008.04490 ; https://doi.org/10.1063/5.0024670. Learned micro-macro reconstruction at a FDM-LBM interface, not proof of this FV-LBM flux contract.
- Moment-based D3Q19 boundary conditions: https://doi.org/10.1002/fld.4856. Relevant precedent for reconstructing incoming populations using moment constraints.
- Taghibakhshi et al., Learning Interface Conditions in Domain Decomposition Solvers: https://arxiv.org/abs/2205.09833. Learned Schwarz interface/preconditioning, distinct mechanism.
- Corbetta et al., Toward learning Lattice Boltzmann collision operators: https://doi.org/10.1140/epje/s10189-023-00267-w. Structural conservation in learned collision operators, not a proof of interface stability.

## Proposed contribution

A common time/area-integrated FV-LBM normal flux, a classical admissible reconstruction, and an optional learned correction restricted to the incoming-population nullspace. Explicit positivity bounds, classical fallback, D2Q9 and D3Q19 algebraic qualification, equal-budget comparisons and independent stability verification.

The nullspace calculation, positivity projection and conservation principles are elementary mathematical tools, not claimed as novel individually. The exact combined architecture has not been established as new. Do not claim first publication, performance gains or global stability without further systematic review and numerical evidence.

## Erratum to the chat derivation

For physical lattice speed c and populations in density units, D = D_out + F_jy/c^2 (not F_jy/c). Here D_out is defined using dimensionless lattice velocities. The archived README has the correct forward formula.

No CFD/training or acceptance-gate changes. #114, #119, #120 and #135 remain authoritative.
