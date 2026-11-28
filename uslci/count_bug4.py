"""Count JSON-LD exchanges recorded in a non-reference flow property (bw2io bug 4 exposure).

Usage: python count_bug4.py <extracted openLCA JSON-LD directory>
An exchange is exposed when its flowProperty differs from its flow's reference flow property
and that property's conversionFactor is not 1. bw2io would import such an amount without
dividing by the conversion factor, so the result is off by the factor 1/conversionFactor.
"""
import json
import os
import sys
from collections import Counter, defaultdict


def load_dir(path):
    out = {}
    if not os.path.isdir(path):
        return out
    for fn in os.listdir(path):
        if fn.endswith(".json"):
            with open(os.path.join(path, fn), encoding="utf-8") as f:
                d = json.load(f)
            out[d["@id"]] = d
    return out


def main(root):
    flows = load_dir(os.path.join(root, "flows"))
    props = load_dir(os.path.join(root, "flow_properties"))
    procs = load_dir(os.path.join(root, "processes"))
    ref_prop, factors, prop_names = {}, {}, {}
    for fid, fl in flows.items():
        factors[fid] = {}
        for fp in fl.get("flowProperties", []):
            pid = fp["flowProperty"]["@id"]
            prop_names[pid] = fp["flowProperty"].get("name", pid)
            factors[fid][pid] = fp.get("conversionFactor", 1.0)
            if fp.get("isRefFlowProperty") or fp.get("referenceFlowProperty"):
                ref_prop[fid] = pid
    total = exposed = harmless = missing = 0
    procs_hit = set()
    by_pair = Counter()
    examples = defaultdict(list)
    for pid, p in procs.items():
        for e in p.get("exchanges", []):
            total += 1
            fid = e["flow"]["@id"]
            ep = e.get("flowProperty", {}).get("@id")
            if fid not in ref_prop or ep is None:
                missing += 1
                continue
            if ep == ref_prop[fid]:
                continue
            cf = factors[fid].get(ep)
            if cf is None or cf == 1:
                harmless += 1
                continue
            exposed += 1
            procs_hit.add(pid)
            key = (prop_names.get(ref_prop[fid]), prop_names.get(ep))
            by_pair[key] += 1
            if len(examples[key]) < 3:
                examples[key].append((p.get("name"), flows[fid].get("name"), e.get("amount"),
                                      e.get("unit", {}).get("name"), cf))
    print(f"processes: {len(procs)}  exchanges: {total}")
    print(f"exchanges in a non-reference property with factor != 1: {exposed} "
          f"({exposed / total:.2%}) in {len(procs_hit)} processes")
    print(f"non-reference property with factor 1 (harmless): {harmless}; unresolved: {missing}")
    for (refp, exp), n in by_pair.most_common():
        print(f"  {n:5d}  reference {refp!r}, recorded in {exp!r}")
        for ex in examples[(refp, exp)]:
            name, flow, amt, unit, cf = ex
            print(f"         e.g. {name[:60]} | {flow[:40]} | {amt} {unit} | factor {cf:.4g} -> off by {1 / cf:.4g}x")


if __name__ == "__main__":
    main(sys.argv[1])
