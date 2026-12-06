# ARGESIM v11.0 Release Report (WP-M14-01 / WP-M14-02)

- **Source Freeze Commit (`SOURCE_SHA`)**: `972d07919bd657f7e3a9d28f36b54147204e4ceb`
- **Frozen Book Build Commit**: `4741c21574a58c48247847b1af11e540136f3f19` (Cloud PDF Validate Run `47618444734`, Artifact `15974283774`)
- **Edition**: `v11.0`
- **Sources SHA-256**: `c8fc8db0ad0aa2b3d3e26cdd4e5a6dd1b603c700e8cd87c2f80e5cf7b3db8d64`

## Deliverable SHA-256 Digest Ledger

- `ARGESIM_Band_I_Grundlagen.pdf`: `8aeb444cea4ee75cdafcf7d951a3fb5f5430d2f29ad4caf9e69380009fe2f564`
- `ARGESIM_Band_II_Solvertechnik.pdf`: `bed195aae4fb460bb5eb4549ca3c5d400523af55346ba5351e9d986f64305f2f`
- `ARGESIM_Band_III_Anwendungen.pdf`: `2d233e962d26acdf5335f8dabce26ae99cc7c832aef6cf98454e62de240f0829`
- `ARGESIM_SOLVER_STUDY.pdf`: `373979936ae6c9afe30a37623fdb4c2133a7e06f8ef06b02159fafa95afee166`
- `ARGESIM_Bachelor_Rechenlabor.zip`: `5a887a85960e5d0eb9b2d5ebb53c120ba277d72a9dbfcf83b00d8ff35554ec50`
- `ARGESIM_Operatoren_Vergleichsstudie.zip`: `ab4c0fa952bb82a906d5577c1040e60bee22e967109fc845babdd2538c5ad952`

## Verification & Findings Closure Summary

- `findings_db_v11.json`: `169/169` verified (`0` open; `M14-PKG-001/002` verified at `SOURCE_SHA`).
- `grand_revision/findings_db.json`: `224` verified, `1` blocked (`M6-BOOK-004` external upstream C18 raw 100 Hz CSV limitation, documented in `ch29`/`appB`/`appD`/`appF`).
- `W08` Visual Page Review (`V11f`): `1,219/1,219` pages (`100.0%`); `P0=0, P1=0, P2=0, actionable_P3=0` across Band I/II/III (`+29 P4` cosmetic non-blocking); `Gesamtausgabe` excluded post-`V10b` per user directive (`V10b` untiled `P0/P1/P2=0` + `V11f` `pdftotext -bbox` PASS).
- `m14_offline_acceptance.py`: `11/11` (`A01..A11`) `PASS` on Core (`7+18`) & Full (`20+18`) with `ARGESIM_FIELD_*` unset.
- `verify_operator_zip.py`: `PASS` (`365` members, `ab4c0fa9...`).
- Docker `build_studienbuch.py --verify-pdf --volume all` & `build_studienbuch.py --check`: `PASS`.
- PR `#106` Disposition: `superseded` (`92256aef15b7c61366984834970d7fbbd776f316` direct ancestor + `ch05`/`ch08` Stoermer-Verlet fixes + `tests/test_pr106_codex_energy.py` `13/13` PASS 100% included).
- **Detached Evidence & Signed External Binding Policy (Weg 2)**: Detached Gates 1-5 reports, `m14_offline_acceptance.json` (which records `archive_source_commit = SOURCE_SHA` separately from `release_candidate_commit`), `ARGESIM_Full_Rechenlabor.zip`, Ed25519 role signoffs, and `release_verdict.json` are stored outside candidate Git commits (`--state-dir`, `--gates-dir`, `--m14-report`, `--full-zip`) and cryptographically bound inside the signed `external_acceptance_sha256` payload. Tracked stale gate snapshots were removed from `docs/quality/grand_revision/gates/` and `docs/quality/didactic_excellence/gates/`.
