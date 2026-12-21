import datetime as dt
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import hazcom27


class TestHazCom27(unittest.TestCase):
    def test_overdue_substance_past_nov_20_2026(self):
        as_of = dt.date(2026, 12, 21)
        res = hazcom27.evaluate_product(
            {"sku_id": "S1", "product_name": "Acetone", "material_type": "substance", "ghs_revision": "Rev 3", "hazard_classes": "Flammable Liquid", "sds_date": "2022-01-01"},
            as_of,
        )
        self.assertEqual(res["priority"], "P0_OVERDUE_SUBSTANCE")
        self.assertEqual(res["compliance_state"], "OVERDUE_ACTIVE_ENFORCEMENT")
        self.assertLess(res["days_to_deadline"], 0)

    def test_mixture_rev7_reclassification_triggers(self):
        as_of = dt.date(2026, 12, 21)
        res = hazcom27.evaluate_product(
            {"sku_id": "M1", "product_name": "Wetted NC", "material_type": "mixture", "ghs_revision": "Rev 3", "hazard_classes": "Desensitized Explosives, Aerosols", "sds_date": "2023-01-01", "container_ml": 50},
            as_of,
        )
        self.assertEqual(res["priority"], "P1_MIXTURE_RECLASSIFICATION")
        self.assertEqual(res["deadline_date"], "2027-11-19")
        self.assertGreaterEqual(len(res["reclassification_triggers"]), 2)
        self.assertTrue(any("Small container" in g for g in res["gaps"]))

    def test_compliant_rev7_catalog_scores_100(self):
        as_of = dt.date(2026, 12, 21)
        rows = [
            {"sku_id": "C1", "product_name": "Clean Mix", "material_type": "mixture", "ghs_revision": "Rev 7", "hazard_classes": ["Aerosols"], "sds_date": "2026-10-01", "container_ml": 50, "small_container_label_updated": True, "section9_updated": True},
        ]
        report = hazcom27.analyze_catalog("CleanChem", rows, as_of)
        self.assertEqual(report["readiness_score"], 100)
        self.assertEqual(report["status"], "COMPLIANT")

    def test_cli_end_to_end(self):
        with tempfile.TemporaryDirectory() as tmp:
            inp = Path(tmp) / "cat.json"
            out = Path(tmp) / "out"
            inp.write_text(json.dumps([
                {"sku_id": "S1", "product_name": "Silane", "material_type": "substance", "ghs_revision": "Rev 3", "hazard_classes": ["Flammable Gas"], "sds_date": "2023-01-01"},
            ]), encoding="utf-8")
            rc = hazcom27.main([str(inp), "--out-dir", str(out), "--as-of", "2026-12-21", "--org", "TestChem"])
            self.assertEqual(rc, 0)
            summary = json.loads((out / "summary.json").read_text(encoding="utf-8"))
            md = (out / "report.md").read_text(encoding="utf-8")
            self.assertEqual(summary["summary"]["p0_overdue_substances"], 1)
            self.assertIn("HazCom27 OSHA 29 CFR 1910.1200 / GHS Rev. 7 Gap Audit: TestChem", md)


if __name__ == "__main__":
    unittest.main()
