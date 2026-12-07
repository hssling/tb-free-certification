# Deviations from ANALYSIS_PLAN.md (frozen 28 Nov 2026)

1. 28 Nov 2026 - D5 values (the plan left the sources to be confirmed). Village sizes: lognormal fitted to Census
   2011 totals without a download: 597,608 inhabited villages, rural population 833,748,852 (mean 1,395) and
   33% of villages under 500 people (Census 2011 Note A-3, villages by population size, as reported on
   censusindia.gov.in). Fitted log-mean 6.680, log-SD 1.059 (median 797). Check against other published shares:
   1,000-1,999 model 22.3% vs about 23%; 2,000-4,999 15.1% vs about 16%; 10,000+ 0.8% vs under 1%; under 200
   9.6% vs 13.7% (82,151 villages), so the smallest villages are slightly under-represented.
   Gram Panchayats: 2,68,603 GPs and traditional local bodies (Local Government Directory via data.gov.in,
   10 Mar 2025); sensitivity 2,55,335 (LGD, June 2025, as cited by IMPRI). Villages per panchayat
   597,608 / 268,603 = 2.22 (1 + Poisson(1.22)).
2. 28 Nov 2026 - Test "incidence 0 and exam_rate 100 -> certified with probability 1" relaxed to >= 0.99:
   villages of a few dozen people can miss the examination threshold by chance (observed 0.992-0.998); a
   separate test with large villages keeps the exact expectation.
3. 28 Nov 2026 - Added a vectorised district rule (tested equal to the scalar rule) for simulation speed.
4. 28 Nov 2026 - Survey cases needed is reported twice: with the empirical drug-data error (as planned; no case
   target in the grid qualifies) and with drug-data error set to 0 (survey sampling only).
5. 28 Nov 2026 - Reproduction of the 2020 awards from published point estimates does not match the reported
   counts (46 awards versus 35; tiers differ). Reported as a finding: awards depended on unpublished claimed
   categories and confidence limits.
6. 28 Nov 2026 - Independent review fixes. (a) The plan's wording "extra error added so that each method's total
   log-SD equals the empirical sigma" was applied at every survey size, deff and q, which made those comparisons
   uninformative by construction. Extra (non-sampling) error is now calibrated once at the 2020 design
   (m = 30, deff 2, q 0.8) and held fixed; sampling error varies. (b) The lower-bound rule now shifts only the
   supported decline (10th percentile = 1 - (e_sup/b) x exp(1.2816 x sqrt(sigma_sup^2 + base_sigma^2))); the
   increase and below-44 gates use point estimates. (c) Survey cases needed is reported as text: "> 300" when no
   grid value qualifies, "<= 30" at the grid floor; the drug-error-free variant is labelled "drug_exact".
   Primary outcomes P1-P3 use the 2020 design and are unchanged.
7. 28 Nov 2026 - Replicates raised from 10,000 to 100,000 per cell (the plan's minimum is 10,000) so that
   numbers quoted from different sections agree to rounding; primary outcomes P2 and P3 now take the
   published-rule values from the same draws as the alternative rules (common random numbers).
8. 28 Nov 2026 - Alternative panchayat rules also run at 50 examined per 1000 (plan: 30 only), because 30 is below
   the handbook's own examination threshold and makes every handbook rule near zero; the exam-30 values (P3) are
   unchanged in definition.
9. 7 Dec 2026 - POST HOC, added after the frozen analysis was complete, so that every reported empirical
   estimate carries an interval (src/tbfree/uncertainty.py, src/run_uncertainty.py; outputs/uncertainty.json;
   outputs/results.json unchanged). Percentile bootstrap over districts (2,000 resamples, seed 20261207) for
   Spearman's rho and weighted kappa between methods, each method's error SD and the shares of districts whose
   single-method tiers differ or whose award changes when one method is dropped; Wilson score intervals for
   shares quoted as counts; the Monte Carlo standard error of simulated probabilities (at most 0.0016 with
   100,000 replicates). No estimate changed.
