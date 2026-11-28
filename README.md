# tbfree: reliability of India's subnational TB-free certification rules

Code and derived data for an analysis of how often India's district "TB-free" award rule and the
TB Mukt Panchayat rule give a different award from the one the true change in TB deserves.

- `ANALYSIS_PLAN.md` - pre-specified analysis (SHA-256 in `ANALYSIS_PLAN.sha256`); deviations in `DEVIATIONS.md`.
- `src/extract/fetch_jeyashree.py` - fetches the open-access 2020 verification table (Europe PMC) and writes
  `data/jeyashree2022_table2.csv` (numbers only; cite Jeyashree K et al., BMJ Open 2022;12:e060197).
- `src/tbfree/` - award rules, empirical analysis, simulations, alternative rules.
- `src/run_all.py` - writes every reported number to `outputs/results.json`.

Run: `python -I -m pytest -q` then `python -I src/run_all.py`.
