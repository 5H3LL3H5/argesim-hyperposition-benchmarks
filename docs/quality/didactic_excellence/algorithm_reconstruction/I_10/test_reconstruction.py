"""Standalone unit tests for I_10 blind algorithm reconstruction."""

from __future__ import annotations

from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import reconstructed_impl as impl  # noqa: E402


class TestI10SelectionAndMOL(unittest.TestCase):
    """Verify selection decisions and MOL spatial/temporal order separation."""

    def test_selection_rules(self) -> None:
        mol_stiff = impl.select_numerical_pipeline(
            has_spatial_derivatives=True,
            alpha_diff=0.1,
            dx=0.02,
            h_obs=0.05,
        )
        self.assertTrue(mol_stiff.spatial_discretization.startswith("MOL"))
        self.assertEqual(mol_stiff.time_integrator, "L_stable_ESDIRK32_Radau_BDF")
        self.assertGreater(mol_stiff.stiffness_indicator, 5.0)

        dae_idx3 = impl.select_numerical_pipeline(algebraic_index=3, has_switching=True)
        self.assertEqual(dae_idx3.dae_strategy, "Index_reduction_or_RATTLE")
        self.assertNotEqual(dae_idx3.hybrid_strategy, "none")

    def test_mol_space_time_error_separation(self) -> None:
        orders = impl.separate_space_time_errors(alpha=0.1, t_end=0.5)
        self.assertGreater(orders["space_order"], 1.9)
        self.assertGreater(orders["time_order"], 1.9)


if __name__ == "__main__":
    unittest.main()
