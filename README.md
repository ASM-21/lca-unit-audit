# lca-unit-audit

Unit-conversion checks across the open LCA stack: Brightway's importer (bw2io), the Federal Elementary Flow List (FEDEFL), and USLCI. Each table that converts units on the way into an LCA result is tested against an oracle that does not share its assumptions: pint for unit algebra, half-life and atomic mass for radionuclides, and the ideal gas law or a cited reference for densities and heating values.

## Findings (Nov 27 to 28, 2026)

| Where | Problem | Effect | Status |
| --- | --- | --- | --- |
| bw2io `DEFAULT_UNITS_CONVERSION` | Time rows inverted (s, min, day, year to hour) | Any SimaPro CSV amount in those units is off by 576x (day) to 7.7e7x (year) | Reported in brightway2-io #360; fix and tests ready |
| bw2io `DEFAULT_UNITS_CONVERSION` | `kWp` converted to megajoule | Power treated as energy: 3 kWp becomes 10.8 MJ | To report |
| bw2io `DEFAULT_UNITS_CONVERSION` | `Nautic mil` is 1547.896 m | 16.4% short of 1852 m | To report |
| bw2io JSON-LD import | Flow property factor never applied | In USLCI FY24 Q1, 1,070 of 50,260 exchanges (71 of 666 processes) import wrong; 992 are water in m3, about 1000x too small | Fix and tests ready |
| FEDEFL alternate units | Methane 1.82 m3 per kg | Should be 1.39 (0 °C) to 1.47 (15 °C); feeds the openLCA Pit gas mapping | To report |
| FEDEFL alternate units | Uranium kBq per kg is U-238 activity only | Mass doubles where total uranium activity is mapped with it | To report as a question |
| FEDEFL alternate units | Oil sand and Uranium ore kg factors are for bitumen and uranium | Converting mined material gives about 10x and 450x too much energy | To report as a question |
| FEDEFL alternate units | K-40 (NRC value 10% low), Silver-110 and Strontium-87 carry metastable-state factors | Small or naming only | To report |
| USLCI releases | Hardwood and softwood heating values swapped, old biomass value | FEDEFL fixed both in Aug 2020 | To report |

Calorie, kcal and Btu differ from pint by 0.04% to 0.14% because those units have several definitions; they are noted, not flagged.

## Layout

| Folder | Script | What it checks | Output |
| --- | --- | --- | --- |
| `bw2io/` | `audit_units_table.py` | Every row of `DEFAULT_UNITS_CONVERSION` against pint (77 of 98 rows are unit algebra) | `units_table_results.csv` |
| `fedefl/` | `fedefl_radionuclides.py` | All 67 kg-per-kBq rows against half-life and atomic mass | `radionuclide_results.csv` |
| `fedefl/` | `check_mappings.py` | Flow mappings that convert units into the flagged flows | `mapping_results.txt` |
| `uslci/` | `count_bug4.py` | Exchanges recorded in a non-reference flow property | `bug4_count_*.txt` |
| `uslci/` | `repro_bug4.py` | Runs bw2io's own JSON-LD strategy and compares with openLCA's amounts | `bug4_repro_fy24q1.txt` |
| `uslci/` | `fedefl_usage.py` | USLCI exchanges that use the flagged FEDEFL factors | `fedefl_factor_usage_*.txt` |

## Rerun

```
pip install -r requirements.txt
python bw2io/audit_units_table.py > bw2io/units_table_results.csv
python fedefl/fedefl_radionuclides.py <fedelemflowlist>/fedelemflowlist/input/ChemicalsFlowableAltUnits.csv
python fedefl/check_mappings.py <fedelemflowlist>/fedelemflowlist/flowmapping
python uslci/count_bug4.py <extracted USLCI JSON-LD folder>
python uslci/repro_bug4.py <extracted USLCI JSON-LD folder>
```

## Data versions

- brightway2-io `main` at f2514e8 (Nov 18, 2026)
- fedelemflowlist at 269319e (Oct 28, 2026)
- USLCI JSON-LD releases from [FLCAC-admin/uslci-content](https://github.com/FLCAC-admin/uslci-content) (`dev` branch, `downloads/`): `uslci_fy24_q1_01_olca2_1_1_json_ld.zip` (full export) and `uslci_fy25_q2_01_olca2_4_1_elci_lib_json_ld.zip` (library export without reference data, so its counts are partial)
- pint 0.26.2; radioactivedecay 0.6.1 (ICRP-107 half-lives, AME2020 atomic masses)
