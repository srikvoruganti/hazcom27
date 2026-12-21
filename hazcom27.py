#!/usr/bin/env python3
"""
HazCom27: OSHA HazCom 2024 (29 CFR 1910.1200 / GHS Rev. 7) SDS & Labeling Gap CLI.

Zero-dependency Python 3 audit tool for chemical manufacturers, importers,
distributors, and industrial employers tracking active substance enforcement
(Nov 20, 2026) and the Nov 19, 2027 mixtures reclassification cliff.
"""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

SUBSTANCE_EMPLOYER_DEADLINE = dt.date(2026, 11, 20)
MIXTURE_MFG_DEADLINE = dt.date(2027, 11, 19)
MIXTURE_EMPLOYER_DEADLINE = dt.date(2028, 5, 19)
FINAL_RULE_EFFECTIVE_DATE = dt.date(2024, 7, 19)

REV7_HIGH_IMPACT_CLASSES = {
    "desensitized explosive": "New GHS Rev. 7 hazard class: Desensitized Explosives (requires new H-statements, pictograms, and Section 2/9 updates)",
    "desensitized explosives": "New GHS Rev. 7 hazard class: Desensitized Explosives (requires new H-statements, pictograms, and Section 2/9 updates)",
    "aerosol": "Expanded GHS Rev. 7 Aerosols class (includes Category 3 non-flammable aerosols and updated precautionary text)",
    "aerosols": "Expanded GHS Rev. 7 Aerosols class (includes Category 3 non-flammable aerosols and updated precautionary text)",
    "chemicals under pressure": "New GHS Rev. 7 Chemicals Under Pressure classification under Aerosols chapter",
    "flammable gas": "GHS Rev. 7 Flammable Gases split into Category 1A (including pyrophoric and chemically unstable gases) and Category 1B",
    "flammable gases": "GHS Rev. 7 Flammable Gases split into Category 1A (including pyrophoric and chemically unstable gases) and Category 1B",
    "pyrophoric gas": "GHS Rev. 7 reclassifies pyrophoric gases under Flammable Gases Category 1A",
}


def parse_date(s: str) -> Optional[dt.date]:
    s = str(s or "").strip()
    if not s:
        return None
    try:
        return dt.date.fromisoformat(s[:10])
    except ValueError:
        return None


def parse_ghs_rev(val: Any) -> int:
    s = str(val or "").strip().lower()
    for ch in ("rev.", "rev", "ghs", "v", " "):
        s = s.replace(ch, "")
    try:
        return int(float(s))
    except ValueError:
        return 3


def parse_bool(val: Any) -> bool:
    if isinstance(val, bool):
        return val
    return str(val or "").strip().lower() in ("true", "yes", "1", "y")


def parse_list(val: Any) -> List[str]:
    if not val:
        return []
    if isinstance(val, list):
        return [str(x).strip() for x in val if str(x).strip()]
    return [x.strip() for x in str(val).replace(";", ",").split(",") if x.strip()]


def load_catalog(input_path: Path) -> Tuple[str, List[Dict[str, Any]]]:
    suffix = input_path.suffix.lower()
    if suffix == ".json":
        data = json.loads(input_path.read_text(encoding="utf-8"))
        if isinstance(data, dict):
            return str(data.get("organization", input_path.stem)), data.get("products", [])
        if isinstance(data, list):
            return input_path.stem, data
        raise ValueError("JSON input must be a list of products or an object with 'products'.")

    if suffix == ".csv":
        with input_path.open("r", encoding="utf-8", newline="") as f:
            return input_path.stem, list(csv.DictReader(f))

    raise ValueError(f"Unsupported input format: {suffix}. Use .csv or .json.")


def evaluate_product(row: Dict[str, Any], as_of: dt.date) -> Dict[str, Any]:
    sku_id = str(row.get("sku_id") or row.get("id") or "SKU").strip()
    name = str(row.get("product_name") or row.get("name") or sku_id).strip()
    mat_type = str(row.get("material_type") or row.get("type") or "mixture").strip().lower()
    if mat_type not in ("substance", "mixture"):
        mat_type = "mixture"
    ghs_rev = parse_ghs_rev(row.get("ghs_revision"))
    hazard_classes = parse_list(row.get("hazard_classes"))
    sds_date = parse_date(str(row.get("sds_date") or ""))
    supplier = str(row.get("supplier") or "Unknown Supplier").strip()
    container_ml = float(row.get("container_ml") or 0)
    small_label_ok = parse_bool(row.get("small_container_label_updated", False))
    sec9_ok = parse_bool(row.get("section9_updated", ghs_rev >= 7))

    gaps: List[str] = []
    reclass_triggers: List[str] = []
    penalty = 0

    for hc in hazard_classes:
        hc_low = hc.lower()
        for key, note in REV7_HIGH_IMPACT_CLASSES.items():
            if key in hc_low and ghs_rev < 7:
                reclass_triggers.append(note)
                break

    if ghs_rev < 7:
        gaps.append(f"SDS authored to GHS Rev. {ghs_rev} (must migrate to OSHA HazCom 2024 / GHS Rev. 7)")
        penalty += 35

    if not sec9_ok:
        gaps.append("Section 9 physical/chemical properties missing Rev. 7 updates (particle characteristics / kinematic viscosity)")
        penalty += 15

    if 0 < container_ml <= 100 and not small_label_ok:
        tier = "<= 3 mL" if container_ml <= 3 else "<= 100 mL"
        gaps.append(f"Small container ({container_ml:g} mL, {tier} tier) requires HazCom 2024 small-container label verification")
        penalty += 15

    if sds_date is None:
        gaps.append("Missing SDS revision date")
        penalty += 15
    elif sds_date < FINAL_RULE_EFFECTIVE_DATE and ghs_rev < 7:
        gaps.append(f"Pre-rule SDS date ({sds_date.isoformat()}) predates July 19, 2024 final rule")
        penalty += 10

    if reclass_triggers:
        penalty += min(25, len(reclass_triggers) * 15)

    # Priority classification
    is_compliant = (ghs_rev >= 7) and len(gaps) == 0
    if is_compliant:
        priority = "P3_COMPLIANT"
        compliance_state = "COMPLIANT"
        deadline = SUBSTANCE_EMPLOYER_DEADLINE if mat_type == "substance" else MIXTURE_MFG_DEADLINE
    elif mat_type == "substance" and as_of > SUBSTANCE_EMPLOYER_DEADLINE:
        priority = "P0_OVERDUE_SUBSTANCE"
        compliance_state = "OVERDUE_ACTIVE_ENFORCEMENT"
        deadline = SUBSTANCE_EMPLOYER_DEADLINE
        penalty = max(penalty, 60)
    elif reclass_triggers:
        priority = "P1_MIXTURE_RECLASSIFICATION"
        compliance_state = "RECLASSIFICATION_REQUIRED"
        deadline = MIXTURE_MFG_DEADLINE
    else:
        priority = "P2_SDS_AND_LABEL_UPDATE"
        compliance_state = "UPDATE_REQUIRED"
        deadline = MIXTURE_MFG_DEADLINE

    days_to_deadline = (deadline - as_of).days
    sku_score = max(0, min(100, 100 - penalty))

    return {
        "sku_id": sku_id,
        "product_name": name,
        "material_type": mat_type,
        "ghs_revision": f"Rev. {ghs_rev}",
        "hazard_classes": hazard_classes,
        "sds_date": sds_date.isoformat() if sds_date else "",
        "supplier": supplier,
        "container_ml": container_ml,
        "compliance_state": compliance_state,
        "priority": priority,
        "deadline_date": deadline.isoformat(),
        "days_to_deadline": days_to_deadline,
        "reclassification_triggers": reclass_triggers,
        "gaps": gaps,
        "sku_score": sku_score,
    }


PRIORITY_RANK = {
    "P0_OVERDUE_SUBSTANCE": 0,
    "P1_MIXTURE_RECLASSIFICATION": 1,
    "P2_SDS_AND_LABEL_UPDATE": 2,
    "P3_COMPLIANT": 3,
}


def analyze_catalog(org: str, rows: List[Dict[str, Any]], as_of: dt.date) -> Dict[str, Any]:
    evaluated = [evaluate_product(r, as_of) for r in rows]
    evaluated.sort(key=lambda x: (PRIORITY_RANK.get(x["priority"], 9), x["days_to_deadline"], x["sku_id"]))

    total = len(evaluated)
    overdue_substances = sum(1 for x in evaluated if x["priority"] == "P0_OVERDUE_SUBSTANCE")
    p1_mixtures = sum(1 for x in evaluated if x["priority"] == "P1_MIXTURE_RECLASSIFICATION")
    p2_updates = sum(1 for x in evaluated if x["priority"] == "P2_SDS_AND_LABEL_UPDATE")
    compliant = sum(1 for x in evaluated if x["priority"] == "P3_COMPLIANT")
    small_container_gaps = sum(1 for x in evaluated if any("Small container" in g for g in x["gaps"]))

    if total == 0:
        readiness_score = 100
    else:
        avg_score = sum(x["sku_score"] for x in evaluated) / total
        overdue_penalty = min(25, overdue_substances * 8)
        readiness_score = max(0, min(100, int(round(avg_score - overdue_penalty))))

    if readiness_score >= 85 and overdue_substances == 0:
        status = "COMPLIANT"
    elif readiness_score >= 60 and overdue_substances == 0:
        status = "IN_PROGRESS"
    else:
        status = "ACTION_REQUIRED"

    return {
        "tool": "HazCom27",
        "organization": org,
        "as_of_date": as_of.isoformat(),
        "deadlines": {
            "substance_employer_deadline": SUBSTANCE_EMPLOYER_DEADLINE.isoformat(),
            "mixture_mfg_deadline": MIXTURE_MFG_DEADLINE.isoformat(),
            "mixture_employer_deadline": MIXTURE_EMPLOYER_DEADLINE.isoformat(),
            "days_to_mixture_mfg_deadline": (MIXTURE_MFG_DEADLINE - as_of).days,
        },
        "readiness_score": readiness_score,
        "status": status,
        "summary": {
            "total_skus": total,
            "p0_overdue_substances": overdue_substances,
            "p1_high_impact_mixtures": p1_mixtures,
            "p2_sds_label_updates": p2_updates,
            "p3_compliant_skus": compliant,
            "small_container_label_gaps": small_container_gaps,
        },
        "products": evaluated,
    }


def render_markdown(report: Dict[str, Any]) -> str:
    s = report["summary"]
    d = report["deadlines"]
    lines: List[str] = [
        f"# HazCom27 OSHA 29 CFR 1910.1200 / GHS Rev. 7 Gap Audit: {report['organization']}",
        "",
        f"- **Audit Date**: {report['as_of_date']}",
        f"- **Readiness Score**: **{report['readiness_score']}/100** ({report['status']})",
        f"- **Substance Deadline (Passed)**: {d['substance_employer_deadline']} (Active Enforcement)",
        f"- **Mixtures Manufacturer/Distributor Cliff**: **{d['mixture_mfg_deadline']}** ({d['days_to_mixture_mfg_deadline']} days remaining)",
        f"- **Catalog Breakdown**: {s['total_skus']} SKUs | P0 Overdue Substances: **{s['p0_overdue_substances']}** | P1 High-Impact Mixtures: **{s['p1_high_impact_mixtures']}** | P2 Updates: {s['p2_sds_label_updates']} | Compliant: {s['p3_compliant_skus']}",
        "",
        "## Priority Reclassification Backlog",
        "",
        "| Priority | SKU | Product | Type | GHS Rev | SDS Date | Deadline | Compliance State |",
        "| --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    for p in report["products"]:
        lines.append(
            f"| {p['priority']} | {p['sku_id']} | {p['product_name']} | {p['material_type']} | {p['ghs_revision']} | {p['sds_date'] or '-'} | {p['deadline_date']} | {p['compliance_state']} |"
        )

    action_items = [p for p in report["products"] if p["gaps"] or p["reclassification_triggers"]]
    if action_items:
        lines.extend(["", "## Required Reclassification & SDS Actions", ""])
        for p in action_items:
            lines.append(f"### {p['sku_id']} - {p['product_name']} ({p['priority']})")
            for trig in p["reclassification_triggers"]:
                lines.append(f"- [Rev. 7 Trigger] {trig}")
            for gap in p["gaps"]:
                lines.append(f"- [Gap] {gap}")
            lines.append("")

    return "\n".join(lines).strip() + "\n"


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="HazCom27: Audit chemical/mixture SDS catalogs against OSHA HazCom 2024 (29 CFR 1910.1200 / GHS Rev. 7)."
    )
    parser.add_argument("input", help="Path to SDS catalog (.csv or .json)")
    parser.add_argument("--out-dir", "-o", default="hazcom27_output", help="Output directory for report.md and summary.json")
    parser.add_argument("--as-of", default="2026-12-21", help="Reference date YYYY-MM-DD (default: 2026-12-21)")
    parser.add_argument("--org", default="", help="Override organization name")
    args = parser.parse_args(argv)

    as_of = parse_date(args.as_of)
    org, rows = load_catalog(Path(args.input))
    if args.org:
        org = args.org

    report = analyze_catalog(org, rows, as_of)
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "summary.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    (out_dir / "report.md").write_text(render_markdown(report), encoding="utf-8")

    s = report["summary"]
    print(
        f"[HazCom27] {report['organization']} | Score: {report['readiness_score']}/100 ({report['status']}) | "
        f"P0 Overdue Substances: {s['p0_overdue_substances']} | P1 Mixtures: {s['p1_high_impact_mixtures']} | "
        f"Compliant: {s['p3_compliant_skus']}/{s['total_skus']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
