# Exact disjoint lineage in a nonuniform shear control

Split the parcel geometrically at the transverse band interfaces before
moving it. In each band one shared exact translation applies to the whole
band. The controlling coordinate stays fixed, so the band images cannot
overlap. A translated parcel cannot silently cross a different axis and
cannot leave the bounded fixture. Preserve both the original source and
the chronological cell-to-cell movements through compositions. Track
opposing shared-face receipts separately before any signed sum.

In the counterflow test two subbands on the same coarse face each move
1/8 cell volume in opposite directions. A single net-face value is zero,
yet both origin receipts are nonzero and the materials have swapped
coarse cells. This is a geometric non-observability example, not a claim
that unresolved sub-face counterflow caused M27. The net alone cannot
infer disjoint donor fragments. An inverse-shear test checks volume
and first moments exactly. Two orthogonal shears also demonstrate that
the splitting order needs an explicit contract.

    python3 -B -m unittest -v test_exact_shear

This exact synthetic control still has a prescribed, piecewise-constant
volume-preserving map. It does not construct such a map from the MAC
velocity field or relax any donor admissibility criterion; no M27/M33 PASS.
