"""Audit bw2io's DEFAULT_UNITS_CONVERSION against pint.

Usage: python audit_units_table.py > units_table_results.csv
Each row that is pure unit algebra is compared with pint and flagged OK (<0.2%),
CHECK (0.2% to 5%), WRONG (>5%) or DIM (dimensional mismatch). Heating values and
dry-matter rows need their cited sources, so they are listed as NOT_ALGEBRA.
Multiplier semantics: amount_in_target = amount_in_source * multiplier.
"""
import csv
import sys

import pint
from bw2io.units import DEFAULT_UNITS_CONVERSION


# SimaPro/bw2io unit string -> pint expression; target unit string -> pint expression.
SOURCE = {
    # Energy
    "PJ": "PJ", "J": "J", "Bt": "Btu", "kilojoule": "kJ", "kWp": "kW", "gigajoule": "GJ",
    "kcal": "kcal", "TJ": "TJ", "cal": "cal", "MWh": "MWh", "TWh": "TWh",
    "watt hour": "Wh", "GWh": "GWh",
    # Mass
    "gram": "g", "t": "t", "lb": "lb", "T": "t", "tn.sh": "short_ton", "pg": "pg",
    "mg": "mg", "kton": "kilotonne", "oz": "oz", "?g": "microgram", "μg": "microgram",
    "tn.lg": "long_ton", "Mtn": "megatonne", "ton": "t", "ng": "ng",
    # Length
    "yard": "yard", "inch": "inch", "mm": "mm", "dm": "dm", "Nautic mil": "nautical_mile",
    "mile": "mile", "cm": "cm", "ft": "ft", "?m": "micrometer", "μm": "micrometer",
    # Length * time
    "miy": "mile * year", "kmy": "km * year",
    # Volume
    "dm3": "dm**3", "cu.in": "inch**3", "cuft": "ft**3", "mm3": "mm**3",
    "gal*": "gallon", "cu.yd": "yard**3", "cm3": "cm**3",
    # Volume * time
    "l*day": "liter * day", "cm3y": "cm**3 * year", "m3day": "m**3 * day",
    # Area
    "sq.mi": "mile**2", "sq.ft": "ft**2", "sq.in": "inch**2", "sq.yd": "yard**2",
    "cm2": "cm**2", "km2": "km**2", "dm2": "dm**2", "acre": "acre", "mm2": "mm**2",
    # Area * time
    "mm2a": "mm**2 * year", "ha a": "hectare * year", "cm2a": "cm**2 * year",
    "km2a": "km**2 * year",
    # Radiation
    "nBq": "nBq", "Becquerel": "Bq", "MBq": "MBq", "?Bq": "microbecquerel",
    "μBq": "microbecquerel", "mBq": "mBq",
    # Time
    "s": "s", "day": "day", "year": "year", "min": "minute",
    # Sector-specific (person and ton counts carried as plain factors)
    "pmi": "mile", "kilogram kilometer": "kg * km", "tmi*": "short_ton * mile",
    "ktkm": "kilotonne * km",
}
TARGET = {
    "megajoule": "MJ", "kilowatt hour": "kWh", "kilogram": "kg", "meter": "m",
    "meter-year": "m * year", "cubic meter": "m**3", "cubic meter-year": "m**3 * year",
    "square meter": "m**2", "square meter-year": "m**2 * year",
    "kilo Becquerel": "kBq", "hour": "hour", "person kilometer": "km",
    "ton kilometer": "t * km",
}
# Rows that are not unit algebra: fuel heating values and dry-matter conventions.
NON_ALGEBRAIC = {
    "Nm3 Europe", "kg-NL", "Nm3-Russia", "Nm3-DZ", "Nm3-GB", "Nm3 - NG", "Nm3- Italy",
    "Nm3 F-v6", "kg-DZ", "kg-DE", "kg-RU", "kg-NO", "Nm3-DE", "Nm3 FR", "Nm3 - EG",
    "Nm3-NL", "kg-GB", "NM3-Norway", "tMS", "tMB", "tOM",
}


def main():
    ureg = pint.UnitRegistry()
    w = csv.writer(sys.stdout)
    w.writerow(["flag", "from", "to", "multiplier", "pint_value", "rel_diff"])
    for f, t, m in DEFAULT_UNITS_CONVERSION:
        if f in NON_ALGEBRAIC:
            w.writerow(["NOT_ALGEBRA", f, t, m, "", ""])
            continue
        try:
            exp = ureg.Quantity(1, SOURCE[f]).to(TARGET[t]).magnitude
        except pint.DimensionalityError:
            w.writerow(["DIM", f, t, m, "", ""])
            continue
        d = m / exp - 1
        flag = "OK" if abs(d) < 0.002 else "CHECK" if abs(d) <= 0.05 else "WRONG"
        w.writerow([flag, f, t, m, f"{exp:.6g}", f"{d:+.4%}"])


if __name__ == "__main__":
    main()
