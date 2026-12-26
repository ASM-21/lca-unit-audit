"""Derive every number in the README findings table (standard library only).

    python tools/findings_numbers.py --uslci <extracted USLCI FY24 Q1 JSON-LD folder> \
        --fedefl <fedelemflowlist checkout at 269319e> > findings_numbers.txt

The committed findings_numbers.txt is this script's output on the pinned inputs;
tools/recheck.py compares a fresh run with it byte for byte.

Most numbers come from the committed result files (bw2io/units_table_results.csv,
fedefl/radionuclide_results.csv, fedefl/mapping_results.txt,
uslci/bug4_count_fy24q1.txt). Three need the raw inputs: the water-flow split of
the exposed USLCI exchanges, and the FEDEFL methane, oil sand and uranium ore
alternate-unit factors. Methane volume per kg is computed here from the ideal gas
law with the ISO 6976 compression factor of methane, so it needs no package.
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
R = 8.314462618          # J/(mol K), exact in SI 2019
P0 = 101325.0            # Pa, 1 atm
M_CH4 = 12.011 + 4 * 1.008   # g/mol, IUPAC conventional atomic weights
Z_CH4 = {0.0: 0.9976, 15.0: 0.9980}   # ISO 6976 compression factor of methane at 1 atm
WATER = ("Water", "Water, fresh", "Water, saline", "Treated drinking water, at plant")


def units_table():
    rows = list(csv.DictReader((ROOT / "bw2io/units_table_results.csv").open(encoding="utf-8")))
    by = {r["from"]: r for r in rows}
    out = [f"bw2io DEFAULT_UNITS_CONVERSION rows: {len(rows)}",
           f"  unit algebra (checked against pint): {sum(r['flag'] != 'NOT_ALGEBRA' for r in rows)}",
           f"  heating value or dry-matter rows (NOT_ALGEBRA): {sum(r['flag'] == 'NOT_ALGEBRA' for r in rows)}",
           "  flags: " + ", ".join(f"{k} {v}" for k, v in sorted(Counter(r["flag"] for r in rows).items()))]
    for unit in ("s", "min", "day", "year"):
        m, p = float(by[unit]["multiplier"]), float(by[unit]["pint_value"])
        off = max(m / p, p / m)
        out.append(f"  {unit} -> hour: bw2io {m:.6g}, pint {p:.6g}, off by {off:.4g}x ({off:.2g}x)")
    kwp = float(by["kWp"]["multiplier"])
    out.append(f"  kWp -> megajoule multiplier {kwp:g}: 3 kWp becomes {3 * kwp:.1f} MJ (flag {by['kWp']['flag']})")
    nm = by["Nautic mil"]
    out.append(f"  Nautic mil: {float(nm['multiplier']):g} m vs pint {nm['pint_value']} m ({nm['rel_diff']})")
    return out


def radionuclides():
    rows = list(csv.DictReader((ROOT / "fedefl/radionuclide_results.csv").open(encoding="utf-8")))
    flags = Counter(r["flag"] for r in rows)
    return [f"FEDEFL kg-per-kBq rows checked: {len(rows)} ("
            + ", ".join(f"{k} {v}" for k, v in sorted(flags.items())) + ")"]


def _load(root: Path, sub: str) -> dict:
    out = {}
    for fn in sorted(os.listdir(root / sub)):
        if fn.endswith(".json"):
            with open(root / sub / fn, encoding="utf-8") as f:
                d = json.load(f)
            out[d["@id"]] = d
    return out


def uslci(root: Path):
    head = (ROOT / "uslci/bug4_count_fy24q1.txt").read_text(encoding="utf-8").splitlines()[:2]
    flows, procs = _load(root, "flows"), _load(root, "processes")
    by_flow_unit = Counter()
    for p in procs.values():
        for e in p.get("exchanges", []):
            fl = flows.get(e["flow"]["@id"])
            ep = e.get("flowProperty", {}).get("@id")
            if fl is None or ep is None:
                continue
            fps = {fp["flowProperty"]["@id"]: fp for fp in fl.get("flowProperties", [])}
            ref = [k for k, fp in fps.items() if fp.get("isRefFlowProperty") or fp.get("referenceFlowProperty")]
            if not ref or ep == ref[0] or fps.get(ep, {}).get("conversionFactor", 1) in (None, 1):
                continue
            by_flow_unit[(fl["name"], e.get("unit", {}).get("name"), 1 / fps[ep]["conversionFactor"])] += 1
    exposed = sum(by_flow_unit.values())
    water = {k: n for k, n in by_flow_unit.items() if k[0] in WATER}
    m3 = sum(n for k, n in water.items() if k[1] == "m3")
    offs = sorted({k[2] for k in water})
    out = ["USLCI FY24 Q1 (count_bug4.py): " + " | ".join(h.strip() for h in head),
           f"  exposed exchanges recounted here: {exposed}",
           f"  of which water flows: {sum(water.values())} ({m3} recorded in m3), "
           f"imported {offs[0]:.4g}x to {offs[-1]:.4g}x too small"]
    for (name, unit, off), n in sorted(water.items(), key=lambda x: -x[1]):
        out.append(f"    {n:4d}  {name} in {unit} (off by {off:.4g}x)")
    return out


def _alt(path: Path, flowable: str, alt: str, ref: str) -> float:
    with open(path, encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f):
            if (r["Flowable"], r["Alternate Unit"], r["Reference Unit"]) == (flowable, alt, ref):
                return float(r["Conversion Factor"])
    raise SystemExit(f"{flowable} {alt}/{ref} not found in {path}")


def fedefl(checkout: Path):
    inp = checkout / "fedelemflowlist" / "input"
    ch4 = _alt(inp / "ChemicalsFlowableAltUnits.csv", "Methane", "m3", "kg")
    out = [f"FEDEFL Methane alternate unit: {ch4:g} m3 per kg"]
    for t, z in Z_CH4.items():
        ideal = R * (273.15 + t) / P0 / (M_CH4 / 1000)
        out.append(f"  at {t:g} °C, 1 atm: ideal gas {ideal:.4f}, real gas (Z = {z}) {ideal * z:.4f} "
                   f"= {ideal * z:.2f} m3 per kg; FEDEFL is {ch4 / (ideal * z) - 1:+.0%}")
    oil = _alt(inp / "GeologicalFlowableAltUnits.csv", "Oil sand", "kg", "MJ")
    ore = _alt(inp / "GeologicalFlowableAltUnits.csv", "Uranium ore", "kg", "MJ")
    maps = (ROOT / "fedefl/mapping_results.txt").read_text(encoding="utf-8")
    ore_mj = float(re.search(r"^openLCA \| Uranium ore, 1\.11 GJ per kg \| kg \| ([\d.]+) \|", maps, re.M).group(1))
    bitumen = float(re.search(r"Oil sand \((\d+)% bitumen\)", maps).group(1)) / 100
    out += [f"FEDEFL Oil sand: {oil:g} kg per MJ = {1 / oil:.1f} MJ per kg (bitumen); "
            f"mined oil sand at {bitumen:.0%} bitumen gets {1 / bitumen:.0f}x too much energy",
            f"FEDEFL Uranium ore: {ore:g} kg per MJ = {1 / ore:.0f} MJ per kg (uranium in LWR); "
            f"ore at {ore_mj:g} MJ per kg (openLCA mapping) gets {1 / ore / ore_mj:.1f}x, about "
            f"{round(1 / ore / ore_mj, -1):.0f}x, too much energy"]
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--uslci", type=Path, required=True)
    ap.add_argument("--fedefl", type=Path, required=True)
    a = ap.parse_args(argv)
    lines = ["# Numbers in the README findings and layout tables, from tools/findings_numbers.py"]
    lines += units_table() + radionuclides() + uslci(a.uslci) + fedefl(a.fedefl)
    sys.stdout.reconfigure(encoding="utf-8", newline="\n")
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
