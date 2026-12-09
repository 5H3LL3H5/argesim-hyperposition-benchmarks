# Separate v12.0 source-edition delta (no build)

This separately committed delta changes only the release producer description
and `REVISION = "v12.0"` at `scripts/build_studienbuch.py:61`, plus this receipt.
The preceding source-correction commit remains separately identifiable in Git.
No PDF, ZIP, artifact hash, old manifest or historical figure name is relabelled.
No not-yet-built book manifest is created.

The convention is explicit: `scripts/release_archive_guard.py::revision` reads
one constant REVISION assignment from the immutable Git producer blob.
`scripts/build_studienbuch.py::_assert_release_policy` compares the requested
edition, loaded producer edition and Git source edition before publication.
The guard accepts an explicit version string, not a hard-coded v11.1 format.
Targeted fixture tests check rejection of old/mismatched editions; the private
package additionally records the final HEAD source/runtime v12.0 agreement and
rejection of requested v11.1 before any build/publication call.

`book/build/build_books.py` and four `book/masters/` files have no v11.1 edition
literal. Existing v11 figure identifiers denote provenance and remain intact.
All build, artifact, PDF/layout and release gates remain NOT VERIFIED. Changing
the source edition is not an artifact acceptance or a release authorization.
