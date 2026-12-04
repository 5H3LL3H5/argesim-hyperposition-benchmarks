# M8 Audit Report: Band III Part 2 (Ch. III.7-III.12) & Appendices C, D, F, E

- **Reviewed Commit**: `a84b939e0b9598293468337d9d98c9029248ac9a`
- **Audit Shard**: `m8_band3_p2` (Reviewers A, B, E, G, H, J, K)
- **Status**: `COMPLETE` (14 confirmed findings: 2 P0, 8 P1, 4 P2)
- **Artifacts**:
  - `docs/quality/didactic_excellence/coverage/m8_band3_p2_coverage.json` (28 coverage records across all sections of `ch29`-`ch34`, `appC`, `appD`, `appE` Part 2, `appF`, `bib_*`, evaluating all 15 Didactic Sufficiency Criteria)
  - `docs/quality/didactic_excellence/findings/m8_band3_p2_findings.json` (`M8-B3B-001`..`M8-B3B-014`, all `status="confirmed"`)

---

## 1. Scope Inspected (Source `.tex`/`.bib` Line-by-Line + Rendered PDF PNGs)

1. `book/canonical/band3/ch29_sciml_grundlagen_c18.tex` (348 lines; `band3` PNG `page-075`..`084`)
2. `book/canonical/band3/ch30_neural_operators.tex` (358 lines; `band3` PNG `page-085`..`094`)
3. `book/canonical/band3/ch31_fehler_ood_uq_hybrid.tex` (332 lines; `band3` PNG `page-095`..`104`)
4. `book/canonical/band3/ch32_modellreduktion_zustandsschaetzung.tex` (369 lines; `band3` PNG `page-105`..`114`)
5. `book/canonical/band3/ch33_mpc_kranregelung_c13.tex` (329 lines; `band3` PNG `page-115`..`122`)
6. `book/canonical/band3/ch34_methodenwahl_forschungsfragen.tex` (266 lines; `band3` PNG `page-123`..`132`)
7. `book/canonical/appendices/appC_beweise_vertraege.tex` (441 lines; `band3` PNG `page-151`..`158`)
8. `book/canonical/appendices/appD_neural_operators_tabellen.tex` (229 lines; `band3` PNG `page-159`..`162`)
9. `book/canonical/appendices/appE_band3_loesungen.tex` (275 lines; `band3` PNG `page-173`..`180`)
10. `book/canonical/appendices/appF_literatur_und_rechenstand.tex` (124 lines; `gesamtausgabe` PNG `page-474`..`476`, omitted from standalone `band3`), plus `bib_core.bib` (506 lines), `bib_band2.bib` (228 lines), `bib_band3.bib` (359 lines; `band3` PNG `page-181`..`185`).

---

## 2. Priority Target Assessments (`DID-004`, `DID-006`, `LB-05`, `Reviewer J`)

### 2.1 Neural Operator Depth (`DID-004`, `ch30`)
- **Confirmed (`M8-B3B-001`, P1)**: All 10 NO families (`FNO`, `TFNO`, `SFNO`, `UNO`, `UQNO`, `FNOGNO`, `GINO`, `LocalNO`, `CoDA-NO`, `Physics-structured & modal`) plus 6 legacy transform kernels are compressed into a 24-line enumeration (`def:III_8_families`, `ch30:78-102`). Only `FNO1d` (4-point DFT) and `ModalPhysicsOperator` (2x2 matrix exp) have worked examples; the chapter has zero architectural/data-flow diagrams and only one bar/scatter comparison plot (`fig_III_08`).
- **Confirmed (`M8-B3B-002`, P1)**: `ch30` conflates published architectures with simplified pure-PyTorch prototypes in `argesim_benchmarks/solvers/sciml/operators.py` (`SFNO2d` uses `m=0` Legendre quadrature instead of full SHT; `UQNO2d` predicts Gaussian NLL mean+scale rather than quantile risk control; `LocalNO2d` uses a fixed grid-dependent `3x3 Conv2d` stencil instead of continuous DISCO kernels; `GINO` uses a `min_dist` proxy; `CoDANO2d` uses pointwise `MultiheadAttention`).
- **Confirmed (`M8-B3B-003`, P1)**: Missing progressive bridge from scalar functions to function-space operators and missing 2D FNO tensor-dimension / two-corner `rfft2` (`weights1`/`weights2`) trace needed for blind `W04` reconstruction.
- **Confirmed (`M8-B3B-004`, P1)**: Broken `\kmax,1` / `\kmax,2` / `\kmax,j` syntax renders stray commas outside subscripts in `ch30:43,81,327` and `appE:82`.

### 2.2 Leitbeispiel `LB-05` Crane / C13 Continuity in Band III (`ch32`-`ch34`)
- **Confirmed (`M8-B3B-005`, P1)**: `ch32` mentions "ein realer Kran" once in the `Leitfrage` (`line 11`) but uses an abstract 2x2 matrix (`bsp:III_10_obsv_kf`) and 1D heat/oscillator examples instead of deriving or testing observability and controllability for the 5-state C13 crane. General **controllability** (`Steuerbarkeit`, Kalman controllability matrix and PBH test for `(A, B)`) is completely absent from both `ch32` and `ch33`. `ch34` Table 12.1 omits `ch32` from `LB-05` Band III.
- **Confirmed (`M8-B3B-006`, P1)**: `ch33` benchmarks `C13AntiSwayLQR` and uses DARE terminal cost `P_f` without deriving discrete-time LQR, DARE, optimal gain `K_LQR`, or anti-sway weighting.
- **Confirmed (`M8-B3B-007`, P0)**: `appE:224` (`sol:III_11_2`) contains a mathematical sign/direction error for the coupled constrained 2-step MPC QP (claiming clamping `u_0=0.50` pushes `u_1*` "weiter nach negativ/kleiner", whereas exact KKT calculation gives `u_1* = -0.216049 N > -0.308087 N`, i.e., less negative). Additionally, `ch33:184` (`bsp:III_11_qp_hand`) clips `u_0=1.0` post-hoc without re-optimizing `u_1` (where the constrained optimum flips from `-1.5404` to `+1.0494 N`), contradicting `Fehlerquelle 4` (`ch33:284`).

### 2.3 Research Completion Boundaries (`DID-006` / `M6-BOOK-004`)
- **Substantially Pass with Minor Caveat (`M8-B3B-013`, P2)**: `ch29`, `appD`, `appF`, and `ch34` transparently disclose the external `M6-BOOK-004` C18 100 Hz raw-data blocker (`c18_digitized_data` SHA-256 `af31e3a2...` vs. missing primary recordings) and separate negative results (`19.67x` 1D rollout blowup, `N=8` small-sample failure, `OOD Param` detector blindness, no CPU break-even on `13x13`). Only `fig_III_07B` (`ch29:142`) ambiguously mixes 5-Hz and 100-Hz labels while plotting 5-Hz subsampled values.
- **Empirical Anomaly Unexplained (`M8-B3B-012`, P2)**: `ch31:153` and `appD:207` report `69.57%` (`16/23`) in-distribution simultaneous field coverage for `UQNO2d` (`sample_max` mode, `n_cal=19`) right below `Satz 2` proving `>= 90%` under exchangeability, without diagnosing `ParameterHoldoutSplit` non-exchangeability or finite-sample variance.

### 2.4 Literature & DOI Integrity (`Reviewer J`, `appF`, `bib_*.bib`)
- **Confirmed (`M8-B3B-008`, P0)**: `zhou2026pcmno` (`arXiv:2611.19753`, `bib_band3.bib:235-241`, `ch31:124`, `appF:99`) could not be verified in arXiv or indexed literature and appears non-existent/misattributed.
- **Confirmed (`M8-B3B-009`, P1)**: 9 further bibliographic entries (`barman2026hno`, `abid2026wlno`, `alvez2026fmno`, `qiu2026residual`, `shikhman2026ood`, `lan2026fluxnet`, `lu2025rno`, `rahman2024codano`, `breitenecker1997c13`) have corrupted author names/initials, altered/truncated titles, omitted co-authors, or wrong publication years; additionally `ch29:125` misattributes the cost-amortization formula `eq:III_7_breakeven` to `berner2026funcspace`.

### 2.5 Visual Engineering & Editorial Quality (`Reviewer G`, `Reviewer K`)
- **Confirmed (`M8-B3B-010`, P1)**: Overlapping scatter labels in `fig_III_08B` (`band3` p. 89), line/label collisions in `fig_III_09B` (`p. 98`), bar-border label overlap in `fig_III_07B` (`p. 78`), and near-invisible dark-green hyperref numbers in `ch31` `laborbox` header (`p. 101`).
- **Confirmed (`M8-B3B-011`, P2)**: `tcolorbox` `\label` resolution prints surrounding subsection numbers (`Satz 7.1.2`, `Bsp. 8.3`, `Alg. 12.4`, `Bsp. 11.3`, etc.) across `ch29`-`ch34` and `appE`, and `\kapref` renders `Abschn.` instead of `Kap.`.
- **Confirmed (`M8-B3B-014`, P2)**: `appF` is excluded from standalone `band3_anwendungen.tex`, internal QA ticket IDs (`M0-P3-*`, `M2-SOL-*`, `M4-SCI-*`) leak into student headings/captions in `appC`/`appD`/`appF`, and narrow `tabularx` columns in `ch34` Table 12.1 and `appF` Table F.2 have stretched justification gaps.

---

## 3. Summary of Findings (`M8-B3B-001`..`M8-B3B-014`)

| ID | Sev | Location | Category | Summary |
|---|---|---|---|---|
| `M8-B3B-001` | P1 | `ch30:75-102` (p. 86) | `neural_operator_depth` | `DID-004`: 10 NO families compressed into 24-line list; no diagrams/worked examples/10-axis per family |
| `M8-B3B-002` | P1 | `ch30:78-102` (p. 87) | `scientific_methodology` | `DID-004`: Conflates published architectures with simplified `operators.py` prototypes |
| `M8-B3B-003` | P1 | `ch30:24-47` (p. 85) | `reconstruction_gap` | Missing progressive bridge & 2D `rfft2` two-corner tensor trace for `W04` |
| `M8-B3B-004` | P1 | `ch30:43,81,327; appE:82` | `mathematical_rigor` | Broken `\kmax,1` / `\kmax,2` / `\kmax,j` subscript syntax |
| `M8-B3B-005` | P1 | `ch32:1-369; ch34:181` | `leitbeispiel_continuity` | `LB-05` C13 crane observability & general controllability missing from `ch32` |
| `M8-B3B-006` | P1 | `ch33:16,213,258` (p. 115) | `didactic_sufficiency` | `LB-05` LQR (`C13AntiSwayLQR`, DARE) referenced without derivation |
| `M8-B3B-007` | P0 | `appE:224; ch33:184` (p. 177) | `mathematical_rigor` | Sign error in constrained QP `u_1*` (`appE:224`) + post-hoc clipping in `ch33:184` |
| `M8-B3B-008` | P0 | `bib_band3.bib:235-241` | `literature_integrity` | Unverified/non-existent `zhou2026pcmno` (`arXiv:2611.19753`) |
| `M8-B3B-009` | P1 | `bib_band3.bib; bib_core.bib; ch29:125` | `literature_integrity` | 9 BibTeX metadata errors + `berner2026funcspace` misattribution |
| `M8-B3B-010` | P1 | `ch30/ch31/ch29` (pp. 78,89,98,101) | `visual_engineering` | Overlapping plot labels (`fig_III_07B/08B/09B`) & dark-on-dark `laborbox` link |
| `M8-B3B-011` | P2 | `ch29-ch34; appE` | `language_editorial` | `tcolorbox` `\label` resolves to subsection numbers; `\kapref` renders `Abschn.` |
| `M8-B3B-012` | P2 | `ch31:69-324; appD:207` | `didactic_sufficiency` | `sample_max` formula gap, unexplained 69.57% coverage vs Satz 2, missing KKT/dual proofs, `ex:III_9_3` title |
| `M8-B3B-013` | P2 | `ch29:142,280` (pp. 78,81) | `scientific_methodology` | Ambiguous 5-Hz vs 100-Hz `fig_III_07B` legend & duplicate `3.` in `laborbox` |
| `M8-B3B-014` | P2 | `appF; appC; appD; ch34` | `language_editorial` | `appF` omitted from `band3`, internal QA IDs in prose, stretched narrow `tabularx` columns |
