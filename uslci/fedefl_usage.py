"""Count exchanges in a JSON-LD export that use the suspect FEDEFL alternate units.
Usage: python fedefl_usage.py <dir>"""
import json, os, sys
from collections import Counter
root = sys.argv[1]
flows = {f[:-5]: json.load(open(os.path.join(root, "flows", f))) for f in os.listdir(os.path.join(root, "flows"))}
watch = {"Uranium", "Methane", "Potassium-40", "Silver-110", "Strontium-87"}
c, procs = Counter(), {}
for f in os.listdir(os.path.join(root, "processes")):
    p = json.load(open(os.path.join(root, "processes", f)))
    for e in p.get("exchanges", []):
        fl = flows.get(e["flow"]["@id"])
        if not fl or fl["name"] not in watch:
            continue
        fpf = {fp["flowProperty"]["@id"]: fp for fp in fl["flowProperties"]}
        ep = fpf.get(e.get("flowProperty", {}).get("@id"), {})
        key = (fl["name"], ep.get("flowProperty", {}).get("name"), e.get("unit", {}).get("name"), bool(ep.get("isRefFlowProperty")))
        c[key] += 1
        procs.setdefault(key, set()).add(p["name"])
for k, n in sorted(c.items()):
    print(f"{n:4d} exchanges in {len(procs[k]):3d} processes | {k[0]} | property {k[1]} | unit {k[2]} | reference property: {k[3]}")
