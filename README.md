# HazCom27

Zero-dependency Python 3 CLI for auditing chemical and mixture Safety Data Sheet (SDS) catalogs against **OSHA HazCom 2024 (29 CFR 1910.1200 / GHS Rev. 7)**.

## Why HazCom27 Exists

Under OSHA's amended Hazard Communication Standard (29 CFR 1910.1200):

- **Substances**: Employer workplace labeling, written program, and training passed **November 20, 2026** (active enforcement with no grace period).
- **Mixtures**: Chemical manufacturers, importers, and distributors face the **November 19, 2027** SDS and labeling deadline (employers **May 19, 2028**).

HazCom27 flags overdue Rev. 3/5 substances and identifies mixtures affected by GHS Rev. 7 classification changes (desensitized explosives, aerosols / chemicals under pressure, flammable gases Category 1A/1B, Section 9 physical property updates, and small-container <= 100 mL / <= 3 mL labeling).

## Quick Start

Requires Python 3.9+ (standard library only, zero third-party packages).

~~~bash
# 1. Generate sample SDS catalogs
python3 make_sample.py

# 2. Audit a legacy industrial catalog
python3 hazcom27.py sample_data/legacy_industrial_catalog/catalog.csv --out-dir sample_output/legacy_industrial_catalog --org "Great Lakes Industrial Coatings"

# 3. Audit a compliant GHS Rev. 7 catalog
python3 hazcom27.py sample_data/compliant_rev7_catalog/catalog.json --out-dir sample_output/compliant_rev7_catalog

# 4. Run unit tests
python3 -m unittest discover -s tests -v
~~~

## License

MIT License. See [LICENSE](LICENSE).
