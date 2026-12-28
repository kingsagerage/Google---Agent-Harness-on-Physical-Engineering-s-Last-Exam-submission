import math
import unittest
from pathlib import Path

from ple_coder.tree.registry import SkillTreeRegistry


class TestEnergyDatacenterLeaves(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        tree_path = Path(__file__).resolve().parents[1] / "ple_coder" / "leaves" / "tree.json"
        cls.reg = SkillTreeRegistry.from_file(tree_path)

    def test_tree_branching_invariance_and_33_verified_leaves(self) -> None:
        leaves = self.reg.tree.leaves()
        self.assertGreaterEqual(len(leaves), 33)
        # Verify b_max <= 5 across every branch (Theorem 89 & Theorem 106 invariance)
        max_b = max(len(n.children) for n in self.reg.tree.nodes.values() if n.kind == "branch")
        self.assertLessEqual(max_b, 5)
        domains = self.reg.tree.get("domains")
        self.assertIn("domains.energy_datacenter", domains.children)

    def test_geothermal_egs_doublet_physics_and_gringarten_drawdown(self) -> None:
        # Multi-stage stimulated Fervo Cape Station-style horizontal EGS doublet (10 km^2 effective fracture area)
        res = self.reg.run_leaf(
            "domains.energy_datacenter.geothermal_egs_doublet",
            {
                "mass_flow_kg_s": 85.0,
                "rock_temp_c": 215.0,
                "injection_temp_c": 75.0,
                "ambient_sink_temp_c": 20.0,
                "well_length_m": 4500.0,
                "casing_id_m": 0.22,
                "fracture_area_m2": 10_000_000.0,
                "project_years": 20.0,
            },
        )
        self.assertTrue(res.ok, res.error)
        out = res.output
        # Q_th = 85 * 4186 * (215 - 75) / 1e6 = 49.8134 MW_th
        self.assertAlmostEqual(out["initial_thermal_mw"], 85.0 * 4186.0 * 140.0 / 1e6, places=3)
        # Carnot efficiency = 1 - (293.15 / 488.15) = 0.39947
        self.assertAlmostEqual(out["eta_carnot"], 1.0 - (293.15 / 488.15), places=4)
        self.assertLess(out["eta_orc"], out["eta_carnot"])
        self.assertGreater(out["initial_net_electric_mw"], 4.0)
        self.assertGreater(out["flexible_dispatch_max_mw"], out["flexible_dispatch_min_mw"])
        self.assertTrue(out["thermo_bounded"])
        self.assertTrue(out["all_checks_passed"])

        # Under-stimulated fracture area (3 km^2) correctly flags thermal drawdown violation
        res_under = self.reg.run_leaf(
            "domains.energy_datacenter.geothermal_egs_doublet",
            {
                "mass_flow_kg_s": 85.0,
                "rock_temp_c": 215.0,
                "injection_temp_c": 75.0,
                "fracture_area_m2": 3_000_000.0,
                "project_years": 20.0,
            },
        )
        self.assertTrue(res_under.ok)
        self.assertFalse(res_under.output["drawdown_feasible"])

        # Monotonicity check: longer project lifetime increases Gringarten thermal drawdown
        res_40 = self.reg.run_leaf(
            "domains.energy_datacenter.geothermal_egs_doublet",
            {
                "mass_flow_kg_s": 85.0,
                "rock_temp_c": 215.0,
                "injection_temp_c": 75.0,
                "fracture_area_m2": 10_000_000.0,
                "project_years": 40.0,
            },
        )
        self.assertTrue(res_40.ok)
        self.assertGreater(res_40.output["thermal_drawdown_c"], out["thermal_drawdown_c"])

    def test_datacenter_cooling_pue_wue_and_n_plus_1(self) -> None:
        res = self.reg.run_leaf(
            "domains.energy_datacenter.datacenter_cooling_pue_wue",
            {
                "it_load_mw": 20.0,
                "power_chain_loss_frac": 0.05,
                "cooling_cop": 5.0,
                "evap_heat_rejection_frac": 0.65,
                "cycles_of_concentration": 5.0,
                "supply_temp_c": 23.0,
                "unit_capacity_mw_th": 4.0,
            },
        )
        self.assertTrue(res.ok, res.error)
        out = res.output
        # power_loss=1.0, heat_load=21.0, cool_elec=4.2, misc=0.4 -> total=25.6 -> PUE=1.28
        self.assertAlmostEqual(out["total_facility_mw"], 25.6, places=4)
        self.assertAlmostEqual(out["pue"], 1.28, places=4)
        # total heat rej = 21.0 + 4.2 = 25.2 MW_th -> ceil(25.2/4.0)+1 = 7+1 = 8 units
        self.assertEqual(out["n_plus_1_units_required"], 8)
        self.assertTrue(out["all_checks_passed"])

    def test_cfe_24x7_dispatch_conservation_and_geothermal_firming(self) -> None:
        # 24-hour 50 MW data-center load with daytime solar curve + Fervo flexible geothermal + BESS
        load = [50.0] * 24
        solar = [0.0] * 6 + [15.0, 30.0, 45.0, 55.0, 60.0, 62.0, 62.0, 58.0, 48.0, 32.0, 14.0, 4.0] + [0.0] * 6
        res = self.reg.run_leaf(
            "domains.energy_datacenter.cfe_24x7_dispatch",
            {
                "load_profile_mw": load,
                "renewable_profile_mw": solar,
                "egs_min_mw": 18.0,
                "egs_max_mw": 45.0,
                "bess_energy_mwh": 120.0,
                "bess_power_mw": 25.0,
                "target_cfe_frac": 0.90,
            },
        )
        self.assertTrue(res.ok, res.error)
        out = res.output
        self.assertEqual(out["hours_simulated"], 24)
        self.assertLess(out["max_hourly_balance_residual_mw"], 1e-9)
        self.assertGreater(out["cfe_24x7_fraction"], 0.95)
        self.assertTrue(out["all_checks_passed"])
        # Peak apparent MVA = 50 / 0.92 = 54.348 -> N+1 with 50 MVA units = 2 + 1 = 3
        self.assertEqual(out["n_plus_1_transformers_required"], 3)


if __name__ == "__main__":
    unittest.main()
