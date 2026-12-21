#!/usr/bin/env python3
"""Generate sample chemical/mixture SDS catalogs for HazCom27."""

from __future__ import annotations

import csv
import json
from pathlib import Path

BASE = Path(__file__).resolve().parent / "sample_data"


def main() -> None:
    legacy_dir = BASE / "legacy_industrial_catalog"
    compliant_dir = BASE / "compliant_rev7_catalog"
    legacy_dir.mkdir(parents=True, exist_ok=True)
    compliant_dir.mkdir(parents=True, exist_ok=True)

    legacy_rows = [
        {"sku_id": "CHM-101", "product_name": "Industrial Acetone 99.5%", "material_type": "substance", "ghs_revision": "Rev 3", "hazard_classes": "Flammable Liquid", "sds_date": "2022-05-14", "supplier": "Midwest Solvents", "container_ml": 1000, "small_container_label_updated": "false", "section9_updated": "false"},
        {"sku_id": "CHM-102", "product_name": "Silane Calibration Gas", "material_type": "substance", "ghs_revision": "Rev 3", "hazard_classes": "Flammable Gas, Pyrophoric Gas", "sds_date": "2023-01-19", "supplier": "CryoSpec Gases", "container_ml": 500, "small_container_label_updated": "false", "section9_updated": "false"},
        {"sku_id": "CHM-103", "product_name": "Nitrocellulose Wetted 30% IPA", "material_type": "mixture", "ghs_revision": "Rev 3", "hazard_classes": "Desensitized Explosives, Flammable Solid", "sds_date": "2021-11-03", "supplier": "CoatingsTech Corp", "container_ml": 4000, "small_container_label_updated": "false", "section9_updated": "false"},
        {"sku_id": "CHM-104", "product_name": "Non-Flammable Precision Duster", "material_type": "mixture", "ghs_revision": "Rev 3", "hazard_classes": "Aerosols, Gas Under Pressure", "sds_date": "2023-08-22", "supplier": "AeroClean Supply", "container_ml": 300, "small_container_label_updated": "false", "section9_updated": "false"},
        {"sku_id": "CHM-105", "product_name": "Pressurized Urethane Foam Adhesive", "material_type": "mixture", "ghs_revision": "Rev 3", "hazard_classes": "Chemicals Under Pressure, Skin Sensitizer", "sds_date": "2024-02-11", "supplier": "BondPro Industrial", "container_ml": 750, "small_container_label_updated": "false", "section9_updated": "false"},
        {"sku_id": "CHM-106", "product_name": "Cyanoacrylate Precision Vial", "material_type": "mixture", "ghs_revision": "Rev 3", "hazard_classes": "Skin Irritant, Eye Irritant", "sds_date": "2023-06-05", "supplier": "BondPro Industrial", "container_ml": 3, "small_container_label_updated": "false", "section9_updated": "false"},
        {"sku_id": "CHM-107", "product_name": "Silicone Mold Release Sample", "material_type": "mixture", "ghs_revision": "Rev 5", "hazard_classes": "Aerosols", "sds_date": "2024-01-10", "supplier": "PolyChem Labs", "container_ml": 50, "small_container_label_updated": "false", "section9_updated": "false"},
        {"sku_id": "CHM-108", "product_name": "Alkaline Degreaser Concentrate", "material_type": "mixture", "ghs_revision": "Rev 3", "hazard_classes": "Corrosive to Metals, Skin Corrosion", "sds_date": "2022-09-30", "supplier": "CleanLine Mfg", "container_ml": 20000, "small_container_label_updated": "true", "section9_updated": "false"},
        {"sku_id": "CHM-109", "product_name": "Hydrochloric Acid 31% Technical", "material_type": "substance", "ghs_revision": "Rev 7", "hazard_classes": "Skin Corrosion", "sds_date": "2026-04-12", "supplier": "Midwest Solvents", "container_ml": 2500, "small_container_label_updated": "true", "section9_updated": "true"},
        {"sku_id": "CHM-110", "product_name": "Epoxy Hardener Part B", "material_type": "mixture", "ghs_revision": "Rev 7", "hazard_classes": "Skin Sensitizer", "sds_date": "2026-09-18", "supplier": "BondPro Industrial", "container_ml": 1000, "small_container_label_updated": "true", "section9_updated": "true"},
    ]

    with (legacy_dir / "catalog.csv").open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(legacy_rows[0].keys()))
        writer.writeheader()
        writer.writerows(legacy_rows)

    compliant_payload = {
        "organization": "ClearChem Specialty Formulators (Rev. 7 Ready)",
        "products": [
            {"sku_id": "CC-01", "product_name": "Isopropyl Alcohol 99%", "material_type": "substance", "ghs_revision": "Rev 7", "hazard_classes": ["Flammable Liquid"], "sds_date": "2026-05-01", "supplier": "Internal", "container_ml": 1000, "small_container_label_updated": True, "section9_updated": True},
            {"sku_id": "CC-02", "product_name": "Precision Coating Blend", "material_type": "mixture", "ghs_revision": "Rev 7", "hazard_classes": ["Aerosols"], "sds_date": "2026-10-15", "supplier": "Internal", "container_ml": 50, "small_container_label_updated": True, "section9_updated": True},
            {"sku_id": "CC-03", "product_name": "Dielectric Cleaner", "material_type": "mixture", "ghs_revision": "Rev 7", "hazard_classes": ["Eye Irritant"], "sds_date": "2026-11-02", "supplier": "Internal", "container_ml": 500, "small_container_label_updated": True, "section9_updated": True},
        ],
    }
    (compliant_dir / "catalog.json").write_text(json.dumps(compliant_payload, indent=2) + "\n", encoding="utf-8")
    print(f"Generated sample data under {BASE}")


if __name__ == "__main__":
    main()
