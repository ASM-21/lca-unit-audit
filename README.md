# lca-unit-audit

**Rule tested:** the unit tables inside open LCA tools can be trusted to convert amounts correctly. **Verdict: Not without checking.** Against oracles that share none of their assumptions, Brightway's importer had five wrong rows and one power-as-energy row, and its JSON-LD import put 1,070 of 50,260 USLCI FY24 Q1 exchanges in the wrong unit. All three bw2io fixes were merged upstream on Dec 15, 2026.

Unit-conversion checks across the open LCA stack: Brightway's importer (bw2io), the Federal Elementary Flow List (FEDEFL), and USLCI. Each table that converts units on the way into an LCA result is tested against an oracle that does not share its assumptions: pint for unit algebra, half-life and atomic mass for radionuclides, and the ideal gas law or a cited reference for densities and heating values.

## Findings (Nov 27 to 28, 2026; status as of Dec 23, 2026)

| Where | Problem | Effect | Status |
| --- | --- | --- | --- |
| bw2io `DEFAULT_UNITS_CONVERSION` | Time rows inverted (s, min, day, year to hour) | Any SimaPro CSV amount in those units is off by 576x (day) to 7.7e7x (year) | Reported in brightway2-io #360; fixed by #361, merged Dec 15, 2026 |
| bw2io `DEFAULT_UNITS_CONVERSION` | `kWp` converted to megajoule | Power treated as energy: 3 kWp becomes 10.8 MJ | Fixed by brightway2-io #363 (row removed), merged Dec 15, 2026 |
| bw2io `DEFAULT_UNITS_CONVERSION` | `Nautic mil` is 1547.896 m | 16.4% short of 1852 m | Fixed by brightway2-io #363, merged Dec 15, 2026 |
| bw2io JSON-LD import | Flow property factor never applied | In USLCI FY24 Q1, 1,070 of 50,260 exchanges (71 of 666 processes) import wrong; 992 are water flows, about 1000x too small (987 of them recorded in m3) | Fixed by brightway2-io #362, merged Dec 15, 2026 |
| FEDEFL alternate units | Methane 1.82 m3 per kg | Should be 1.39 (0 °C) to 1.47 (15 °C); feeds the openLCA Pit gas mapping | Reported as fedelemflowlist #236 (Dec 18, 2026), open |
| FEDEFL alternate units | Uranium kBq per kg is U-238 activity only | Mass doubles where total uranium activity is mapped with it | To report as a question |
| FEDEFL alternate units | Oil sand and Uranium ore kg factors are for bitumen and uranium | Converting mined material gives about 10x and 450x too much energy | To report as a question |
| FEDEFL alternate units | K-40 (NRC value 10% low), Silver-110 and Strontium-87 carry metastable-state factors | Small or naming only | To report |
| USLCI releases | Hardwood and softwood heating values swapped, old biomass value | FEDEFL fixed both in Aug 2020 | To report |

Calorie, kcal and Btu differ from pint by 0.04% to 0.14% because those units have several definitions; they are noted, not flagged.

Every count, factor and multiple in this table and in the layout table below is
derived in [`findings_numbers.txt`](findings_numbers.txt) by
`tools/findings_numbers.py`, from the committed result files and the pinned
inputs (methane volume per kg from the ideal gas law with the ISO 6976
compression factor). The other numbers are identifiers: brightway2-io #360 to
#363, fedelemflowlist #236, dates, commit hashes and package versions.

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
python tools/findings_numbers.py --uslci <extracted FY24 Q1 JSON-LD folder> --fedefl <fedelemflowlist checkout> > findings_numbers.txt
```

## Data versions

- brightway2-io `main` at f2514e8 (Nov 18, 2026)
- fedelemflowlist at 269319e (Oct 28, 2026)
- USLCI JSON-LD releases from [FLCAC-admin/uslci-content](https://github.com/FLCAC-admin/uslci-content) (`dev` branch, `downloads/`): `uslci_fy24_q1_01_olca2_1_1_json_ld.zip` (full export) and `uslci_fy25_q2_01_olca2_4_1_elci_lib_json_ld.zip` (library export without reference data, so its counts are partial)
- pint 0.26.2; radioactivedecay 0.6.1 (ICRP-107 half-lives, AME2020 atomic masses)

## Recheck without installing anything

`tools/recheck.py` uses only the standard library. It reruns the three
stdlib scripts and `tools/findings_numbers.py` and compares their output with
the committed files byte for byte, checks every multiplier in `bw2io/units_table_results.csv` against the
table it was computed from, and, given a later `bw2io/units.py`, says which
flagged rows have since changed. It reads the bw2io table with a small
arithmetic evaluator over the parsed source, so no upstream code is run.

```
python tools/recheck.py --uslci <extracted FY24 Q1 JSON-LD folder> \
    --fedefl <fedelemflowlist checkout at 269319e> \
    --bw2io-units <bw2io/units.py at f2514e8> --bw2io-units-now <bw2io/units.py at main>
```

Last run Dec 23, 2026, from fresh downloads: all four checks pass, and on
bw2io `main` the four time rows and the nautical mile row are corrected and
the `kWp` row is gone. The same day, with pint 0.26.2, radioactivedecay 0.6.1
and bw2io 0.9.17 installed, `audit_units_table.py` (on the f2514e8 table),
`fedefl_radionuclides.py` and `repro_bug4.py` also reproduced their committed
files exactly.

Rerun Dec 26, 2026, on the same pinned inputs: every committed result file
reproduced (`audit_units_table.py` apart from a bw2io import warning that the
logger prints to stdout), and all five `recheck.py` checks pass, including the
new `findings_numbers.txt` check.

The fixes are on bw2io `main` but not yet in a PyPI release: bw2io 0.9.17, the
newest on PyPI on Dec 23, 2026, still has all five wrong table rows, the `kWp`
row, and the JSON-LD factor bug (1,070 of 1,070 exposed USLCI exchanges still
import wrong). Anyone installing from PyPI should check their SimaPro time
units and JSON-LD water amounts until the next release.

## Citing

See `CITATION.cff` (ORCID 0009-0004-8758-2687).

## License

Code: Apache-2.0, see `LICENSE`. The result files hold small extracts of
brightway2-io (BSD-3-Clause), fedelemflowlist (MIT) and USLCI (MIT); see
`NOTICE`.

## Independence

This is an independent personal project by Andrew Morrissey, done on my own
time and separate from my employment. Nothing from my employer is connected
to it or used in it. It uses only public open-source tools and public LCA
data.

---

Part of **Rules of thumb, tested**: common advice checked against public data.
All projects: https://asm-21.github.io/ASM/research/
