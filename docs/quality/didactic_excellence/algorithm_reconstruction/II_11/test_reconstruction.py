"""Standalone unit tests for II_11 blind algorithm reconstruction."""

from __future__ import annotations

from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import reconstructed_impl as impl  # noqa: E402


class TestII11D2Q9(unittest.TestCase):
    """Verify D2Q9 mass conservation, AoS vs SoA equivalence, and equilibrium invariants."""

    def test_exact_mass_conservation_and_aos_soa_equivalence(self) -> None:
        n = 9
        tau = 0.8
        omega = 1.0 / tau
        u_lid = 0.08
        f_soa = impl.init_d2q9_rest(n, rho0=1.0, layout="SoA")
        fn_soa = [0.0] * len(f_soa)
        f_aos = impl.init_d2q9_rest(n, rho0=1.0, layout="AoS")
        fn_aos = [0.0] * len(f_aos)
        m0 = impl.total_mass(f_soa)

        for _ in range(25):
            f_soa, fn_soa = impl.d2q9_step(f_soa, fn_soa, n, omega, u_lid, layout="SoA")
            f_aos, fn_aos = impl.d2q9_step(f_aos, fn_aos, n, omega, u_lid, layout="AoS")

        # Note: Ladd moving-lid bounce-back with c_kx != 0 has net anti-symmetric sum
        # over +-c_kx across constant-rho lid, preserving mass to machine precision!
        self.assertAlmostEqual(impl.total_mass(f_soa), m0, places=10)
        _, ux_s, uy_s = impl.macroscopic_fields(f_soa, n, layout="SoA")
        _, ux_a, uy_a = impl.macroscopic_fields(f_aos, n, layout="AoS")
        max_diff = max(
            abs(ux_s[y][x] - ux_a[y][x]) + abs(uy_s[y][x] - uy_a[y][x])
            for y in range(n)
            for x in range(n)
        )
        self.assertLess(max_diff, 1e-14)
        # Positive x-velocity near lid
        self.assertGreater(ux_s[n - 1][n // 2], 0.01)

    def test_equilibrium_moments_and_viscosity(self) -> None:
        self.assertAlmostEqual(sum(impl.KW), 1.0, places=15)
        self.assertAlmostEqual(impl.chapman_enskog_viscosity(0.8), 0.1, places=15)


if __name__ == "__main__":
    unittest.main()
