"""Run bw2io's own JSON-LD unit strategy on a USLCI export and compare with openLCA semantics.
Usage: python repro_bug4.py <extracted JSON-LD dir>
Loads the export with bw2io's JSONLDImporter, then applies json_ld_convert_unit_to_reference_unit
(the strategy the importer runs) to the unallocated data, so allocation factors do not mix in."""
import copy, json, os, sys, tempfile
os.environ.setdefault("BRIGHTWAY_DIR", tempfile.mkdtemp())
import bw2data as bd
from bw2io.importers.json_ld import JSONLDImporter
from bw2io.strategies import json_ld_convert_unit_to_reference_unit

root = sys.argv[1]
bd.projects.set_current("bug4-repro")
raw = JSONLDImporter(root, "uslci").data
out = json_ld_convert_unit_to_reference_unit(copy.deepcopy(raw))
unit_cf = {u["@id"]: u["conversionFactor"] for g in raw["unit_groups"].values() for u in g["units"]}

worst, n, ratios = [], 0, {}
for pid, p in raw["processes"].items():
    for i, e in enumerate(p["exchanges"]):
        fl = raw["flows"][e["flow"]["@id"]]
        fpf = {fp["flowProperty"]["@id"]: fp for fp in fl["flowProperties"]}
        ep = fpf[e["flowProperty"]["@id"]]
        if ep.get("isRefFlowProperty") or ep.get("referenceFlowProperty") or ep["conversionFactor"] == 1:
            continue
        correct = e["amount"] * unit_cf[e["unit"]["@id"]] / ep["conversionFactor"]
        got = out["processes"][pid]["exchanges"][i]["amount"]
        n += 1
        r = got / correct if correct else float("nan")
        ratios[(fl["name"], ep["flowProperty"]["name"])] = r
        worst.append((p["name"], fl["name"], e["amount"], e["unit"]["name"], correct, got,
                      out["processes"][pid]["exchanges"][i]["unit"], r))
print(f"exposed exchanges checked against bw2io output: {n}")
for name in ["Methylene diphenyl diisocyanate", "Calcium carbonate, ground, 20 micron"]:
    for w in worst:
        if w[0].startswith(name):
            print(f"{w[0][:60]} | {w[1][:40]}\n   raw {w[2]:.6g} {w[3]} -> openLCA {w[4]:.6g} {w[6]}, bw2io {w[5]:.6g} {w[6]} (bw2io/correct = {w[7]:.4g})")
print("distinct flow x property ratios (bw2io/correct):")
for (f, prop), r in sorted(ratios.items(), key=lambda x: -abs(__import__('math').log10(abs(x[1])))):
    print(f"   {r:10.4g}  {f[:50]} recorded in {prop}")
