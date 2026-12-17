# Local exact geometric lineage control for M27 / M33

Test geometry is a list of nonoverlapping axis-aligned liquid parcels
already clipped to source cells. A single uniform translation is a
bijection; use exact rational arithmetic to clip against target cells
before phase averaging. Each resulting parcel carries the source cell,
source parcel index and physical label. Per-source volume and the shifted
first moments close exactly. A parcel crossing three axes can have eight
disjoint target pieces. Touching at a boundary does not join source
labels. Missing parcel geometry, overlapping interiors, or transport
outside the declared bounded domain are errors, not permission to
supply an invented interface. There is no minimum phase volume.

The equal-volume/equal-first-moment single slab and two separated slabs
export 0 and 1/8 of a cell volume respectively for the same translation.
An exact subcell-width fixture near 1.37e-13 splits into two tracked
pieces. This does not claim the failed 32³ cell has that geometry;
it shows what information would allow a conservative attribution
without using a volume-based fallback.

    python3 -B -m unittest -v

Why this is not yet a solver change: the accepted PLIC path stores
face phase flux and averaged cell fractions, not these physical parcel
locations. In a projected MAC velocity field the maps are not globally
uniform, and independently translated cell pieces can overlap or leave
holes. You cannot apply this fixture cell-by-cell to that velocity field.
The next interface must consume a single disjoint, volume-conserving
partition with shared-face receipts, preserve donor lineage forward
through an accepted step, and deny reconstruction when a fragment lacks
support. A real diagonal neighbor or matching cell first moment is
not such a receipt. No new M27 or M33 acceptance; no modified thresholds.
