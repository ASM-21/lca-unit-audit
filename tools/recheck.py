"""Recheck the committed results without installing anything (standard library only).

    python tools/recheck.py --uslci <extracted USLCI FY24 Q1 JSON-LD folder> \
        --fedefl <fedelemflowlist checkout> --bw2io-units <bw2io/units.py at f2514e8> \
        [--bw2io-units-now <bw2io/units.py at a later commit>]

What it checks:
- uslci/count_bug4.py and uslci/fedefl_usage.py reproduce the committed
  bug4_count_fy24q1.txt and fedefl_factor_usage_fy24q1.txt exactly;
- fedefl/check_mappings.py reproduces fedefl/mapping_results.txt exactly;
- with both --uslci and --fedefl, tools/findings_numbers.py reproduces
  findings_numbers.txt (every number in the README findings and layout tables);
- every multiplier in bw2io/units_table_results.csv matches the
  DEFAULT_UNITS_CONVERSION table it was computed from;
- with --bw2io-units-now, which flagged rows a later bw2io has changed.

The pint and radioactivedecay oracles themselves are not rerun here; that
needs the packages in requirements.txt.

The bw2io table is read with a small arithmetic evaluator over the parsed
syntax tree, so no upstream code is executed.
"""

from __future__ import annotations

import argparse
import ast
import csv
import operator
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OPS = {ast.Mult: operator.mul, ast.Div: operator.truediv, ast.Add: operator.add,
       ast.Sub: operator.sub, ast.Pow: operator.pow}


def _ev(node):
    if isinstance(node, ast.Constant):
        return node.value
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
        return -_ev(node.operand)
    if isinstance(node, ast.BinOp) and type(node.op) in OPS:
        return OPS[type(node.op)](_ev(node.left), _ev(node.right))
    if isinstance(node, ast.Tuple):
        return tuple(_ev(e) for e in node.elts)
    raise ValueError(f"unexpected syntax in units table: {ast.dump(node)[:80]}")


def units_table(path: Path) -> dict:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign) and any(getattr(t, "id", "") == "DEFAULT_UNITS_CONVERSION" for t in node.targets):
            return {(a, b): m for a, b, m in (_ev(e) for e in node.value.elts)}
    raise SystemExit(f"DEFAULT_UNITS_CONVERSION not found in {path}")


def same_output(script: str, arg: Path, committed: str) -> bool:
    out = subprocess.run([sys.executable, "-I", str(ROOT / script), str(arg)], capture_output=True, text=True)
    want = (ROOT / committed).read_text(encoding="utf-8")
    ok = out.returncode == 0 and out.stdout == want
    print(f"{'ok  ' if ok else 'FAIL'} {committed} reproduced by {script}")
    return ok


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--uslci", type=Path)
    ap.add_argument("--fedefl", type=Path)
    ap.add_argument("--bw2io-units", type=Path)
    ap.add_argument("--bw2io-units-now", type=Path)
    a = ap.parse_args(argv)
    ok = True
    if a.uslci:
        ok &= same_output("uslci/count_bug4.py", a.uslci, "uslci/bug4_count_fy24q1.txt")
        ok &= same_output("uslci/fedefl_usage.py", a.uslci, "uslci/fedefl_factor_usage_fy24q1.txt")
    if a.fedefl:
        ok &= same_output("fedefl/check_mappings.py", a.fedefl / "fedelemflowlist" / "flowmapping",
                          "fedefl/mapping_results.txt")
    if a.uslci and a.fedefl:
        out = subprocess.run([sys.executable, "-I", str(ROOT / "tools/findings_numbers.py"),
                              "--uslci", str(a.uslci), "--fedefl", str(a.fedefl)], capture_output=True)
        good = out.returncode == 0 and out.stdout == (ROOT / "findings_numbers.txt").read_bytes()
        print(f"{'ok  ' if good else 'FAIL'} findings_numbers.txt reproduced by tools/findings_numbers.py")
        ok &= good
    if a.bw2io_units:
        table = units_table(a.bw2io_units)
        rows = list(csv.DictReader((ROOT / "bw2io/units_table_results.csv").open(encoding="utf-8")))
        bad = [r["from"] for r in rows
               if abs(float(r["multiplier"]) - table.get((r["from"], r["to"]), float("nan"))) > 1e-9 * max(1.0, abs(float(r["multiplier"])))
               or (r["from"], r["to"]) not in table]
        good = not bad and len(rows) == len(table)
        print(f"{'ok  ' if good else 'FAIL'} units_table_results.csv matches the audited table ({len(rows)} rows)"
              + (f"; mismatched: {bad}" if bad else ""))
        ok &= good
        if a.bw2io_units_now:
            now = units_table(a.bw2io_units_now)
            for r in rows:
                if r["flag"] in ("WRONG", "DIM"):
                    key = (r["from"], r["to"])
                    state = "removed" if key not in now else ("changed to %r" % now[key] if now[key] != table[key] else "unchanged")
                    print(f"     flagged {r['from']} -> {r['to']}: {state}")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
