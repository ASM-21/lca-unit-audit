"""List FEDEFL flow-mapping rows that convert units for the flows flagged in the audit.

Usage: python check_mappings.py <fedelemflowlist/flowmapping directory>
Prints every mapping into Methane with a unit change, and every mapping into
Uranium (resource), Uranium ore or Oil sand, with its conversion factor.
"""
import csv
import glob
import os
import sys


def main(folder):
    rows = set()
    for path in sorted(glob.glob(os.path.join(folder, "*.csv"))):
        with open(path, encoding="utf-8-sig", newline="") as f:
            for r in csv.DictReader(f):
                target = r["TargetFlowName"]
                unit_change = r["SourceUnit"] != r["TargetUnit"]
                if (target == "Methane" and unit_change and "CO2" not in r["SourceUnit"]
                        and r["SourceUnit"] not in ("MT", "kg", "t")) \
                        or target in ("Uranium ore", "Oil sand") \
                        or (target == "Uranium" and unit_change):
                    rows.add((os.path.basename(path)[:-4], r["SourceFlowName"], r["SourceUnit"],
                              r["ConversionFactor"], target, r["TargetUnit"]))
    print("mapping | source flow | source unit | factor | target flow | target unit")
    for row in sorted(rows):
        print(" | ".join(row))


if __name__ == "__main__":
    main(sys.argv[1])
