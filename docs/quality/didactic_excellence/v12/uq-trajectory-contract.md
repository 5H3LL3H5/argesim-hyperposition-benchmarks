# A132-UQ-T01 | Split-conformal calibration by trajectory

## Scope and Git pins

| Role | Commit | Tree |
| --- | --- | --- |
| Reviewed remote Draft #152 | `eec9f956f048899c525ce2184ba0656d4bf13fa9` | `0e695be04308be99d677a2ee8810c67c49188375` |
| Local integration parent including the source and DFG follow-up | `83326052cb13bac1eb14c0a9b85746e4007c6890` | `1892b713539ff2ddee4e6efc99b9ee0eb21ae09f` |

The exact tested target and its tree are in `git.txt` of the accompanying
commit-pinned evidence package. The package also contains the Git patch,
`results.tsv`, command transcripts, the author test logs and independent
review. The historical Astra delta on the reviewed remote head retains its
scope. [Draft #152](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/pull/152) / [Astra delta #132](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/issues/132#issuecomment-7533015917)

## API and observation contract

- `argesim_benchmarks/solvers/sciml/operators.py`: `fit(mean, scale, targets)`
  counts entries on axis 0. `sample_max` uses one maximum over the remaining
  axes per entry. A complete trajectory stored as `(m,T,C,H,W)` can already be
  one entry under that contract. `pixel_wise` uses separate coordinate ranks
  and keeps its fixed per-sample shape check in `intervals`.
- `fit_trajectories(mean, scale, targets, trajectory_ids=...)` requires
  `mode="sample_max"` and one ID per axis-0 row. Form the residual
  `abs(y-mu)/max(scale,1e-6)` at every entry, reduce across retained axes and
  then maximize across rows sharing an ID. For `m` grouped scores, select the
  one-based order statistic `ceil((m+1)*(1-alpha))`. The shared rank code
  uses the exact rational value of the decimal spelling of `alpha`, so a
  floating-point subtraction cannot change the behavior at integer ranks.
  Explicit IDs support
  interleaving, unequal row counts and composite keys. Use a sequence of
  nonempty strings, finite real numeric IDs (excluding booleans), or tuples
  of valid IDs. Numeric and string NumPy vectors and numeric Torch vectors
  can also supply scalar IDs. Missing IDs and invalid labels are rejected.
- If `k>m`, raise `ValueError` by default. With explicit
  `allow_insufficient=True`, publish an unbounded interval. Shape, input
  finiteness and any computed-score checks precede state publication. Failed
  refits preserve the previous quantile, fitted mode, interval behavior and
  metadata. The existing floating-point checks in `intervals` reject
  representability failures separately from the explicit unbounded case.
- A successful fit publishes `calibration_unit`, `coverage_target`,
  `raw_sample_count`, `trajectory_count`, `rank_unit_count`, `rank` and
  `observation_rule`. `n_cal` is the number of units used in the rank. Sample
  fitting leaves `trajectory_count` unknown.
- `argesim_benchmarks/experiments/sciml_operator_study.py` passes the IDs at
  `cal_idx` to the grouped fit. The diffusion generator supplies one target
  field per unique trajectory ID at horizon 0.4. The summary describes a
  simultaneous field band at that fixed horizon. The existing numeric fields
  remain available. Unique IDs preserve the old quantile and intervals on
  fixed predictions. Reported archived diffusion metrics retain their
  original scope.

## Exact checks in the regular test suite

| Control | Expected result |
| --- | --- |
| 2 trajectories x 10 repeated scores, legacy flat fit | 20 rows, rank 19, threshold `max(Z1,Z2)`, 4 of 6 relative orderings covered = 2/3 |
| Same data, grouped fit | 2 scores, rank 3, error by default, explicit infinity if requested |
| 11 trajectories x 10 repeated scores | Flat rank 100 selects the tenth distinct score and covers 5/6. Grouped rank 11 covers 11/12. |
| 90% finite-band transition | 8 trajectories give rank 9 with no finite threshold. 9 trajectories give rank 9 with a finite threshold. |
| Floating-point rank boundaries | The float immediately below 0.1 requires rank 10 for 9 trajectories. The nominal numeric value 0.7 with 9 units uses rank 3 in both fit paths. |
| Shape, grouping and scaling | Tensor time axis and flat grouped rows give the same band. Replication, interleaving, group order and bijective ID relabeling leave it invariant. Unequal groups use the largest locally normalized residual. |
| Transaction and integration | Invalid groups, nonfinite data and overflowing scores preserve valid fit state. Existing interval tests cover half-width and endpoint overflow. Fixed predictions and a mocked study run verify unique-ID parity and metadata from the actual calibration split. |

Regression functions are in `tests/test_sciml_operators.py` under
`test_conformal_trajectory_*` alongside the existing finite-value, fit and
interval tests. The exact test-rank totals use enumeration, with no Monte
Carlo sampling. An earlier fixed-source AST audit, where available to the
reviewer, is historical evidence. This change uses direct production-class
regressions for the current code.

The author's targeted execution uses `python -m pytest -q -rs -p
no:cacheprovider tests/test_sciml_operators.py -k 'conformal or four_way_split
or pipeline_rejects'`, the existing v12 and Band III source tests, the
LaTeX static and figure guards, W05, atlas regeneration in check mode,
traceability, ASCII, Ruff and `git diff --check`. Exact executed invocations,
versions, exit codes and test/skip counts are in the attached evidence.

## Book scope and limits

- III.9 `subsubsec:III_9_conformal_trajectories` and
  `eq:III_9_trajectory_score` follow the existing theorem and proof at
  `satz:III_9_conformal`. They derive the grouped guarantee and include the
  5/6 and 11/12 exercise controls.
- III.8 `fig:III_08_atlas_uqno`, `subsubsec:III_8_fam_uqno`, and
  `alg:III_8_pipeline` bind the axes, the group split and the grouped fit to
  their actual semantics.
- Exchangeability of whole objects under the same observation rule is a
  caller assumption. Time points within one trajectory may be dependent.
  The proof works in exact arithmetic. Floating-point interval endpoints
  can round on ties at the boundary. The event covers the specified
  observed times and coordinates. Coverage
  between observations, for longer horizons or under distribution shift
  needs separate evidence. The grouped calibration has no `pixel_wise`
  mode. There was no fitted multi-step diffusion evaluation in this task.
- Full book/PDF, hosted CI, newly trained models, full benchmarks and CFD
  results are NOT VERIFIED for this follow-up. The author evidence is not
  the independent acceptance record.
