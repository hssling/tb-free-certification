# tbfree: reliability of India's subnational TB-free certification rules

Code and derived data for an analysis of how often India's district "TB-free" award rule and the
TB Mukt Panchayat rule give a different award from the one the true change in TB deserves.

## Contents

- `ANALYSIS_PLAN.md` - pre-specified analysis, fingerprinted before analysis (SHA-256 in `ANALYSIS_PLAN.sha256`);
  every departure is listed in `DEVIATIONS.md`.
- `src/extract/fetch_jeyashree.py` - fetches the open-access 2020 verification paper (Europe PMC) and writes
  `data/jeyashree2022_table2.csv` (73 districts, three 2020 incidence estimates and the 2015 baseline). Cite
  Jeyashree K et al., BMJ Open 2022;12:e060197 when using the table.
- `src/tbfree/` - award rules (`rules.py`), empirical analysis of the 2020 round (`empirical.py`), district and
  panchayat simulations (`sim_district.py`, `sim_panchayat.py`) and alternative rules (`policy.py`).
- `src/run_all.py` - writes every reported number to `outputs/results.json` (byte-identical on rerun; fixed seed).
- `src/run_uncertainty.py` - post hoc (DEVIATIONS.md entry 9): bootstrap and Wilson 95% intervals for the
  empirical estimates and the Monte Carlo error of the simulations, in `outputs/uncertainty.json`.
- `src/figures.py` - Figures 1-3 from the results.
- `tests/` - unit tests; `tools/mutation_check.py` alters each rule threshold and confirms a test fails.
- `data_raw/` - SHA-256 digests and URLs of the source documents (the documents are not redistributed).

## Run

```
python -I -m pip install numpy==2.3.5 scipy==1.16.3 pytest==9.0.0 matplotlib==3.10.7
python -I -m pytest -q
python -I src/run_all.py
python -I src/run_uncertainty.py
python -I src/figures.py
python -I tools/mutation_check.py
```

## Licences

Code: MIT (`LICENSE`). Derived data and outputs: CC BY-NC 4.0 (`LICENSE-DATA`).

## Citation

Siddalingaiah H S. Reliability of India's subnational TB-free certification rules: code, extracted data,
simulation outputs and analysis plan. Version 1.1.0. Zenodo; 2026. doi:10.5281/zenodo.24926969
(https://doi.org/10.5281/zenodo.24926969). Version 1.0.0: doi:10.5281/zenodo.24649032. See also `CITATION.cff`.
