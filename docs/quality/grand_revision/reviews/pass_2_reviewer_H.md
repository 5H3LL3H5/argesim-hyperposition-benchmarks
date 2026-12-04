# Pass 2 Verification -- Reviewer H (Bachelor Student & Empirical Challenger)

- **Repository:** `/home/lstenzel/argesim-hyperposition-benchmarks`
- **Branch:** `rev/m7-reviews-and-release`
- **Pass 1 Findings Audited:** `M7-H-001`..`M7-H-017` (`docs/quality/grand_revision/findings/m7_pass1_H.csv`) + `M6-BOOK-003`
- **New / Reopened Pass 2 Findings:** `docs/quality/grand_revision/findings/m7_pass2_H.csv` (`P0=0, P1=0, P2=4, P3=0`)
- **Pass-2 Verdict:** **CONDITIONAL PASS (All 6 P1 blockers genuinely resolved; 4 residual P2 items require final polish & Gate-1 re-merge before release)**

---

## 1. Executive Summary & Pass-2 Verdict

All **6 P1 findings** (`M7-H-001`..`M7-H-006`) and **9 of 10 P2 findings** from Pass 1 (`M6-BOOK-003`, `M7-H-007`..`M7-H-014`) have been genuinely fixed in the LaTeX sources, figure generator, standalone lab scripts, and rebuilt 4-volume PDFs (`Band I` 164p, `Band II` 172p, `Band III` 185p, `ARGESIM_SOLVER_STUDY.pdf` 481p):

- **Zero P0 and Zero P1 issues remain.** Every standalone `labs/**/pruefen.py` (all 3), `kapitelvergleich.py`, and `auditproben.py` now execute cleanly from the checkout without `PYTHONPATH` (`rc=0`), all 20 `labs/*/evaluate.py` pass (`20/20`), all 4 C++20 kernels pass, all 75 smoke benchmark tasks pass (`75/75`), all `142` exercises across `ch01..ch34` match `142` solutions in Appendix E (`0` missing), and every Python `lstlisting` in `ch21..ch34` executes with `rc=0`.
- However, independent Pass-2 probing caught **four concrete P2 items** (logged in `m7_pass2_H.csv`) despite `findings_db.csv` marking all `M7-H-*` rows `verified`:
  1. **`M7-H2-001` (unfixed remainder of `M7-H-015`):** `ch33_mpc_kranregelung_c13.tex:283` (and rebuilt `ARGESIM_SOLVER_STUDY.pdf`) still prints `$2{,}146\,\unit{rad}$` instead of `$2{,}163\,\unit{rad}$` (`m4_mpc_crane_study.json`: `2.1629214 rad`).
  2. **`M7-H2-002` (new Pass-1 regression from `M6-BOOK-003`):** `ch22_speicher_parallel_performance.tex:379` now cites non-existent `tests/test_parallel_scaling.py` (actual tests are `tests/test_performance.py` and `tests/test_parallel_runtime.py`).
  3. **`M7-H2-003` (offline `--full-lab` ZIP empirical failure):** Inside an extracted `scripts/build_studienbuch.py --full-lab` bundle running isolated (`env -u PYTHONPATH -u PYTHONHOME python3 -I -B`), the legacy `rechenlabor/**/pruefen.py` scripts (`3/3`) and `labs/core_bachelor/experiments/pruefen.py` pass (`rc=0`), **but `labs/kavitaet_kleingitter/experiments/pruefen.py` and `labs/kavitaet_vollgitter/experiments/src/pruefen.py` inside the ZIP fail (`rc=1`)** with `FileNotFoundError` on missing `docs/lehrbuch/gesamtausgabe/pakete/Feldpakete.json`.
  4. **`M7-H2-004` (unfixed remainder of `M7-H-016`):** `ch29..ch31` still omit an inline `[operators]` / `ops-venv312` note above listings (`ch30`/`ch31` fail `ModuleNotFoundError: torch` on stdlib Python). In addition, `merge_revision_state.py --check` (`Gate 'fast'`) currently fails (`exit 1`) due to unmerged `m7_pass2_*.csv` fragments (including a malformed CSV line in `m7_pass2_D.csv:2`), requiring a clean `merge_revision_state.py` run after Pass-2 fixes.

---

## 2. Per-Finding Pass-2 Verification Table (`M7-H-001`..`M7-H-017` & `M6-BOOK-003`)

| ID | Sev | Pass-1 Issue | Pass-2 Empirical Status | Concrete Pass-2 Evidence |
|---|---|---|---|---|
| `M7-H-001` | P1 | Wrong C01 ODEs in `ch24` & `appB`; swapped `r`/`f` labels | **VERIFIED FIXED** | `ch24:29-35` & `appB:129-140` now match `c01_lithium_cluster.py` (`3r+2m+f`); `r`=Trimer, `f`=Monomer. |
| `M7-H-002` | P1 | C21 Shockley diode sign/root-interval errors in `ch24`, `appB`, `sol:III_2_4` | **VERIFIED FIXED** | `ch24:117-123,200-213,353`, `appB:248`, `appE_band3_p1:164-172` fixed (`b - z + R2*I_S*(exp(z/U_T)-1)=0`, `0 < b < b_turn`, `b_turn=0.228167 V` in `sol:III_2_4`, `0.280158 V` in `Band III`/`Gesamtausgabe` PDFs). |
| `M7-H-003` | P1 | Stale `M0-P3-004` pass counts in `ch24` (`5/57,28/57,52/57,53/57`) | **VERIFIED FIXED** | `ch24:280,292,294-296` updated to `4/57`, `26/57`, `49/57`, `51/57`; confirmed in `ARGESIM_SOLVER_STUDY.pdf`. |
| `M7-H-004` | P1 | C01 figure/caption used `r+2m+f` instead of `3r+2m+f` | **VERIFIED FIXED** | `generate_band1_figures.py:433-444`, `ch02:219`, and `ARGESIM_Band_I_Grundlagen.pdf` show `3r + 2m + f` and `r(t) (R-Zentren, 3-atomig)`. |
| `M7-H-005` | P1 | `ch21` LBM algorithm Pull-Streaming vs Push-Streaming mismatch | **VERIFIED FIXED** | `ch21:300` updated to `Push-Streaming`; confirmed in `ARGESIM_Band_II_Solvertechnik.pdf`. |
| `M7-H-006` | P1 | Standalone `labs/**/pruefen.py`, `kapitelvergleich.py`, `auditproben.py` fail (`rc=1`) | **VERIFIED FIXED (checkout)** | All 5 scripts pass (`rc=0`) directly without `PYTHONPATH`; see new `M7-H2-003` for `--full-lab` ZIP `labs/kavitaet_*` mirror. |
| `M6-BOOK-003` | P2 | `ch02` missing `merksatz`; `ch22` missing `fehlerquelle` | **VERIFIED FIXED (regression in `ch22:379`)** | `ch02:401-403` (`\begin{merksatz}`) and `ch22:385-393` (`\begin{fehlerquelle}`) added; new `ch22:379` `laborbox` cites missing `tests/test_parallel_scaling.py` (`M7-H2-002`). |
| `M7-H-007` | P2 | 7 stale `Anhang B` refs in Band II / `appE_band2_p1` | **VERIFIED FIXED** | Global regex check finds `0` stale `Anhang B` refs (`ch11`, `ch12`, `ch14`, `ch15`, `appE_band2_p1` now point to `Anhang C`). |
| `M7-H-008` | P2 | 4 non-existent test/CSV repo paths in `ch08`, `ch14..16`, `appC`, `appF` | **VERIFIED FIXED** | `test_verif_dae_rattle`, `test_verif_roots_hybrid`, `test_nsa_devs`, `rechenlabor/qss_pruefung` -> `0` hits; updated paths verified on disk (`appC:19`, `appF:69`, etc.). |
| `M7-H-009` | P2 | Sign contradiction in `ch18` `ex:II_8_4` vs `sol:II_8_4` | **VERIFIED FIXED** | `ch18:309-315` and `appE_band2:146-154` aligned on `dx/dt = a_{11} q + u_0 (a_{11} < 0)` and `p'' + a_{11} p' = a_{11} x' - 2 q_2`. |
| `M7-H-010` | P2 | Unedited `"(Wait: ...)"` draft note in `appE_band2:176` | **VERIFIED FIXED** | Removed in `appE_band2:180`; `0` hits in `.tex` and `ARGESIM_Band_II_Solvertechnik.pdf`. |
| `M7-H-011` | P2 | `Kavitation` instead of `Kavitaet` (`ch01`, `ch27`, `ch28`) | **VERIFIED FIXED** | `0` hits of `Kavitation` across all `.tex` files and `ARGESIM_SOLVER_STUDY.pdf`. |
| `M7-H-012` | P2 | `ch27:88` omitted `-1` overlap in `315 + 128 = 442` | **VERIFIED FIXED** | `ch27:99` now explicitly writes `315 + 128 - 1 = 442`; verified in `ARGESIM_SOLVER_STUDY.pdf`. |
| `M7-H-013` | P2 | 6 `\kapref` macro misuse bugs (`Kapitel~\kapref`, `\kapref{sec:...}`) | **VERIFIED FIXED** | Global scan across `book/canonical/**/*.tex` returns `0` occurrences. |
| `M7-H-014` | P2 | `cp2_feldlabor`, `cp2_genauigkeit`, `transferatlas` unlinked in book | **VERIFIED FIXED** | `ch27:228` links both CP2 labs; `appD`, `00_frontmatter.tex`, `ch25`, `ch34` link `transferatlas`. |
| `M7-H-015` | P2 | Typos in `ch33:283` (`2,146` vs `2,163`), `ch08:237`, `ch10:322`, `ch26:99` | **PARTIAL (`ch33:283` OPEN -> `M7-H2-001`)** | `ch08:237` (`0`), `ch10:322` (`verl\"assliche`), `ch26:99` (`Porenspeichervolumen`) fixed; `ch33:283` still prints `2,146 rad`. |
| `M7-H-016` | P2 | Gate 1 `merge_revision_state_check` & `ch29..31` inline `torch`/venv notice | **PARTIAL (`ch29..31` & Gate 1 -> `M7-H2-004`)** | `ch29..31` pass in `ops-venv312` (`45.98s, 4.53s, 1.99s`), still lack inline venv notice (`M7-H2-004`); `Gate 'fast'` currently exits `1` on unmerged Pass-2 CSVs (`merge_revision_state_check`). |
| `M7-H-017` | P3 | Band I forward-ref signposts & `argesim` binary vs `python3 -m` | **VERIFIED ACCEPTABLE** | `ch11`/`ch12` signatures & `README.md` clean; `python3 -m argesim_benchmarks` commands all work cleanly. |

---

## 3. Empirical Pass-2 Test Log (Sequential, Thread-Pinned)

All runs executed sequentially with `OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1`:

| Command / Check | Exit / Result | Details |
|---|---|---|
| `python3 labs/core_bachelor/experiments/pruefen.py` | PASS (`rc=0`) | All `34` Python sub-programs pass without `PYTHONPATH`. |
| `python3 labs/core_bachelor/experiments/kapitelvergleich.py` | PASS (`rc=0`) | Chapters 1..17 checks pass without `PYTHONPATH`. |
| `python3 labs/core_bachelor/experiments/auditproben.py` | PASS (`rc=0`) | `RK4`, `QSS2`, `D2Q9`, `DP5(4)` probes pass without `PYTHONPATH`. |
| `python3 labs/kavitaet_kleingitter/experiments/pruefen.py` | PASS (`rc=0`) | `221` configs, `198` field rechecks pass without `PYTHONPATH`. |
| `python3 labs/kavitaet_vollgitter/experiments/src/pruefen.py` | PASS (`rc=0`) | `103` configs, `75` field comparisons pass without `PYTHONPATH`. |
| `python3 scripts/build_studienbuch.py --check` | PASS (`rc=0`) | Canonical manuscript/exercise/lab check clean. |
| `--full-lab` ZIP + `env -u PYTHONPATH -u PYTHONHOME python3 -I -B pruefen.py` | **PARTIAL** (`4/6` PASS, `2/6` FAIL) | `pruefen.py` (root), `rechenlabor/kavitaet_kleingitter/pruefen.py`, `rechenlabor/kavitaet_vollgitter/src/pruefen.py`, `labs/core_bachelor/experiments/pruefen.py` PASS (`rc=0`); `labs/kavitaet_kleingitter/experiments/pruefen.py` & `labs/kavitaet_vollgitter/experiments/src/pruefen.py` FAIL (`rc=1`, missing `Feldpakete.json` -> `M7-H2-003`). |
| All 20 `labs/*/evaluate.py` | PASS (`20/20`) | Executed sequentially (`rc=0` for all 20). |
| `python3 labs/_shared/field_loader.py --verify` | PASS (`rc=0`) | `10 archive(s), 252817273 bytes verified`. |
| `make -C argesim_benchmarks/kernels test` | PASS (`4/4`) | `cavity_d2q9`, `gruppen_qss34`, `rhs_vertrag`, `calendar_bench` (`allocs=0`, `max_diff=0`). |
| `python3 -m argesim_benchmarks.cli run-suite --profile smoke` | PASS (`75/75`) | `passed=75, failed=0, total=75`. |
| `ch21..ch34` Python `lstlisting` extractions | PASS (`14/14` code blocks) | `ch21` #2 (`0.73s`), `ch22` #1 (`0.03s`) & #2 (`0.43s`), `ch23..ch28`, `ch32..ch33` on `python3`; `ch29` (`45.98s`), `ch30` (`4.53s`), `ch31` (`1.99s`) on `ops-venv312`; `ch34` #1 comment-only CLI block skipped. |
| `python3 scripts/verify_traceability.py` | PASS (`rc=0`) | `38 record(s) across 6 file(s)`. |
| `python3 scripts/check_ascii.py` | PASS (`rc=0`) | `2237 files checked (317 legacy allowlisted)`. |
| `python3 scripts/merge_revision_state.py --check` | FAIL (`rc=1`) | Stale `findings_db.*`/`coverage_summary.json` vs Pass-2 CSVs + malformed row in `m7_pass2_D.csv:2`. |
| `python3 scripts/run_quality_gates.py --gate fast` | FAIL (`rc=1`, `20.07s`) | `compileall`, `ruff`, `check_ascii`, `build_studienbuch --check`, `77` core unit tests, `17` smoke tasks PASS; `merge_revision_state_check` FAIL. |
| Exercise <-> Appendix E 1:1 parity + PDF checks | PASS | `142` `ex:` labels match `142` `sol:` labels (`0` missing); `pdfinfo` shows `164/172/185/481` pages; `pdftotext` confirms key Pass-1 fixes (plus open `ch33:283` `2,146`). |

---

## 4. Before-vs-After Scores (1-10 Scale, With Evidence)

| Dimension | Pass 1 (Before) | Pass 2 (After) | Evidence & Rationale |
|---|---|---|---|
| **Bachelor Readability & Mathematical Trustworthiness** | **6.5 / 10** | **9.0 / 10** | Pass 1 caught wrong C01 ODEs (`ch24`, `appB`), wrong C01 figure balance (`r+2m+f`), C21 Shockley diode sign/root-interval errors & wrong `sol:III_2_4`, stale `ch24` pass counts, `Pull`/`Push` mismatch (`ch21`), `ch18` sign contradiction, `(Wait: ...)` draft note, `8x Kavitation`, and broken `\kapref`/`Anhang B` refs. Pass 2 verified all major math/didactic repairs in both `.tex` and rebuilt PDFs (`Band I..III` + 481p `Gesamtausgabe`), leaving only `ch33:283` (`2,146` vs `2,163`), `ch22:379` (`test_parallel_scaling.py`), and inline `ops-venv312` notices in `ch29..ch31`. |
| **Reproducible Laboratories & Standalone Execution** | **6.0 / 10** | **8.8 / 10** | Pass 1 showed `20/20` `evaluate.py` passed, **but `5/5` standalone scripts** (`labs/**/pruefen.py`, `kapitelvergleich.py`, `auditproben.py`) crashed (`rc=1`) and `3/20` labs lacked book links. Pass 2 confirmed `5/5` standalone scripts pass directly from checkout (`rc=0`), `20/20` `evaluate.py` pass, `20/20` labs are linked in the book, and `4/6` `pruefen.py` entrypoints inside the unpacked `--full-lab` ZIP pass in isolated `python3 -I -B`, with only the duplicate `labs/kavitaet_*` mirror inside `--full-lab` failing due to omitted `Feldpakete.json` (`M7-H2-003`). |
