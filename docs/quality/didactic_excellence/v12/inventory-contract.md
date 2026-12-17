# Reproducible current-source inventory contract

Historical comparison remains fd16647b3a08f2453e329d3e4bba21eb95228bbb.
The previous ledger at c2bb9a78466e92dddba3d5aee6a6769ca6d04be7 supplies
historical associations and editorial listing kinds. No previous candidate
line, end boundary or candidate hash is trusted. Every nonempty historical
base hash is verified against the original Git source before regeneration.

`python scripts/refresh_v12_inventories.py` regenerates both CSVs.
`python scripts/refresh_v12_inventories.py --check --revision HEAD` compares
all candidate lines, inclusive end lines, block SHA-256 values and anchor
coverage against the exact Git source at HEAD. Without --revision the same
check reads the working tree and rejects stale data after editing.

Section bytes start at chapter/section/subsection/subsubsection and end just
before the next such heading, including intervening paragraph/exercise labels.
The [section inventory](section-inventory.csv) includes the DOF section. Its anchors include the Exitcode
paragraph. The exercise anchor belongs to the unnumbered exercise subsection.
All three anchors are independently checked for exactly one owning block.
Listing bytes include begin/end delimiters with outer whitespace stripped,
matching the historical ledger convention. Nested algorithm/listing blocks
are both recorded in the [listing inventory](listing-inventory.csv). Inclusive end lines are explicit new fields.
Editorial kinds remain historical; a changed listing count/order fails rather
than silently assigning a new kind. This is mechanical currency, not a verdict
on didactic sufficiency or independent review completion.

`tests/test_v12_inventories.py` inserts a paragraph in a copy of the FSAL
section. It proves that both old CSVs become invalid: even when the section
start stays unchanged its hash/end boundary changes, while later listing lines
shift. The real sources remain untouched by this negative test.
