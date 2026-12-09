# Version declaration review (no artifact relabelling)

The author candidate is intended for later v12.0 review/build, but the release
producer still declares `REVISION = "v11.1"` at
`scripts/build_studienbuch.py:61`; its module description also says v11.1.
The constant feeds metadata/manifest edition and verification (notably
`_assert_release_policy`, edition values at lines 349, 366, 726-728,
827-837 at the base). A later authorized version delta must change this
producer declaration to v12.0 and validate the release-contract tests before
building. Merely passing a new edition is rejected by the producer contract.

`book/build/build_books.py` is the canonical PDF builder; the four masters in
`book/masters/` have titles and metadata but no v11.1 edition literal.
No canonical TeX v11.1 edition literal was found. Existing figure filenames
with v11 suffixes identify provenance and must not be renamed as a shortcut.
Historical manifests, PDFs and archives remain bound to their original pins.

No version delta is applied or offered as a ready release patch: this task
requests identification and makes the delta optional only if clearly expected.
The author correction scope supplies no separate release/version instruction.
The producer's v11.1 declaration is therefore an explicit remaining prerequisite
for a later authorized v12.0 build, not an artificial PASS or relabelled output.
