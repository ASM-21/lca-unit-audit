"""Audit FEDEFL radionuclide alternate-unit factors (kg per kBq) against physics.

Oracle: kg/kBq = M / (lambda * N_A), with M in g/mol and lambda = ln2 / t_half [1/s].
Half-lives from ICRP-107, atomic masses from AME2020 (radioactivedecay package).
Flags: OK (<0.2%), CHECK (0.2% to 5%, consistent with a 2-significant-figure source),
WRONG (>5%), NODATA (nuclide not in the decay dataset, e.g. stable).
"""
import csv
import math
import sys

import radioactivedecay as rd

NA = 6.02214076e23
SYMBOL = {
    "Actinium": "Ac", "Americium": "Am", "Antimony": "Sb", "Argon": "Ar", "Barium": "Ba",
    "Cadmium": "Cd", "Carbon": "C", "Cerium": "Ce", "Cesium": "Cs", "Chromium": "Cr",
    "Cobalt": "Co", "Curium": "Cm", "Iodine": "I", "Iron": "Fe", "Krypton": "Kr",
    "Lanthanum": "La", "Lead": "Pb", "Manganese": "Mn", "Molybdenum": "Mo",
    "Neptunium": "Np", "Niobium": "Nb", "Plutonium": "Pu", "Polonium": "Po",
    "Potassium": "K", "Promethium": "Pm", "Radium": "Ra", "Radon": "Rn",
    "Ruthenium": "Ru", "Silver": "Ag", "Sodium": "Na", "Strontium": "Sr",
    "Technetium": "Tc", "Tellurium": "Te", "Thorium": "Th", "Uranium": "U",
    "Xenon": "Xe", "Yttrium": "Y", "Zinc": "Zn", "Zirconium": "Zr",
}


def to_nuclide(name):
    if name == "Tritium":
        return "H-3"
    elem, mass = name.rsplit("-", 1)
    return f"{SYMBOL[elem]}-{mass}"


def kg_per_kbq(nuc):
    n = rd.Nuclide(nuc)
    t = n.half_life("s")
    if not math.isfinite(t):
        return None, t
    lam = math.log(2) / t
    return n.atomic_mass / (lam * NA), t


def main(path):
    rows = []
    with open(path, newline="") as f:
        for r in csv.DictReader(f):
            if r["Alternate Unit"] == "kg" and r["Reference Unit"] == "kBq":
                rows.append(r)
    out = []
    for r in rows:
        name, cf = r["Flowable"], float(r["Conversion Factor"])
        nuc = to_nuclide(name)
        try:
            phys, t = kg_per_kbq(nuc)
        except Exception as e:  # not in dataset
            phys, t = None, None
        implied_tbq_g = 1e-12 / cf  # source specific activity implied by the factor
        if phys is None:
            flag, diff = "NODATA", float("nan")
        else:
            diff = cf / phys - 1
            flag = "OK" if abs(diff) < 0.002 else "CHECK" if abs(diff) <= 0.05 else "WRONG"
        out.append((flag, name, nuc, cf, phys, diff, implied_tbq_g, t))
    w = csv.writer(sys.stdout)
    w.writerow(["flag", "flowable", "nuclide", "fedefl_kg_per_kBq", "physics_kg_per_kBq",
                "rel_diff", "implied_source_TBq_per_g", "half_life_s"])
    for o in sorted(out, key=lambda x: (x[0] != "WRONG", x[0] != "NODATA", -abs(x[5]) if x[5] == x[5] else 0)):
        w.writerow([o[0], o[1], o[2], f"{o[3]:.3g}", "" if o[4] is None else f"{o[4]:.4g}",
                    "" if o[5] != o[5] else f"{o[5]:+.2%}", f"{o[6]:.3g}",
                    "" if o[7] is None else f"{o[7]:.4g}"])


if __name__ == "__main__":
    main(sys.argv[1])
