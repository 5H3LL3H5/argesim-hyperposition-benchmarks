# M33: Geometry observability in exact arithmetic

A full unit tangential cross-section with one central liquid slab and a
cross-section with two thinner separated liquid slabs can have equal
volume fraction and all three equal first moments. Unit cross-section
in y and z makes those first moments half the volume. The two x
constructions are symmetric about one half, so their x first moments
also coincide. Their second moments and number of connected x
components differ. This is an exact information limit for a local
VOF-and-centroid criterion, not a result about an independently tracked
surface.

The standalone test uses BigInt dyadic endpoints and exact moments:
widths 2^-3, 2^-10, and 2^-70, reflected controls, and a negative test
for overlapping geometry. Seven checks passed. Run
`node m33-observability.mjs`. No original experiment data are required.

For the next solver experiment, require actual evidence of connected
provenance, or reject when the discrete representation does not
distinguish a transported trace from a real lamella. Do not infer the
topology from a tiny fraction alone. This is not a new M33 PASS or
permission to fill in unsupported curvature.
