# MAC symmetric stress: discrete work/energy control

Normal strain is formed at the pressure cells from opposed MAC faces.
Off-diagonal strain is formed at interior edges with both staggered
derivatives at the same location and harmonic material weighting.
A single row operator gives the stress force by its negative transpose,
so discrete stress work is minus nonnegative dissipation. Normal wall
velocity is zero by omission of outer faces, and outer tangential shear
rows are omitted (free-slip); this is not yet a no-slip stress closure.

The isolated C++20 control uses discontinuous positive viscosity and
a nontrivial field. It recovers discrete adjoint reciprocity and
stress power -1.88364e-5 with dissipation +1.88364e-5; closure in the
printed check is zero. At an interior staggered edge, the antisymmetric
rotation contributions cancel whereas equal-sign shear derivatives add.
A rest field gives identically zero force. UBSan reproduced the output.
Run `c++ -std=c++20 -O2 test.cpp -o /tmp/wall-stress && /tmp/wall-stress`.

No time integration or contact-line model yet. Next derive an admissible
stress time step and verify it against the scalar shear limit;
wall no-slip and cut-cell traction are separate requirements.
