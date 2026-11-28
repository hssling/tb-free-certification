# Analysis plan: reliability of India's subnational TB-free certification rules

Version 1.0, 28 November 2026. Frozen before any analysis of the 2020 verification data; the SHA-256 of this
file is in ANALYSIS_PLAN.sha256. Changes after freezing are recorded in DEVIATIONS.md with date and reason.
Author: Siddalingaiah H S (sole).

## Questions
Q1. How far do the three verification methods agree in the 2020 round of district claims?
Q2. How often would the published district rule give a different award from the one the true decline deserves?
Q3. How often would a Gram Panchayat be certified "TB Mukt" by chance, and does stronger case finding lower its
    chance of certification?
Q4. Do simple alternative rules reduce misclassification while keeping the incentive?

## Data
D1. Jeyashree K et al., BMJ Open 2022;12:e060197 (PMC9340578), Table 2: for 73 claimant districts, 2020 TB
    incidence per 100,000 by the indirect, direct (community survey) and drug-data methods, and the modelled 2015
    baseline. Table 1: decision criteria. Survey design: inverse sampling to 30 bacteriologically confirmed cases.
D2. India TB Report 2023: award thresholds (20/40/60/80% decline since 2015) and round results.
D3. TB Mukt Panchayat Handbook (Central TB Division): panchayat rule; presumptive examination rate and
    notification rate met in more than 80% of villages, plus 3 of 4 other indicators.
D4. Press Information Bureau World TB Day documents 2025 and 2026: 46,118 Gram Panchayats certified for 2024;
    national incidence 187 per 100,000 in 2024.
D5. Village population size classes (Census 2011) and the Gram Panchayat count (Local Government Directory):
    sources to be confirmed before Q3 is computed; the values used are recorded in DEVIATIONS.md.

## Rules as implemented
District rule (D1 Table 1, D2), applied to the available estimates of a district:
1. any estimate more than 1.10 x baseline: no award;
2. all available estimates below 44 per 100,000 (at least two available): TB-free;
3. otherwise the supported decline is the second-largest of three declines (the smaller of two when one estimate
   is missing); tiers: >= 80% TB-free, >= 60% Gold, >= 40% Silver, >= 20% Bronze, else none.
Claimed categories and confidence limits are not published, so the "increase of up to 10%" and "upgrade to a
higher category" rows of D1 Table 1 are not applied. Sensitivity: 80% decline treated as Gold rather than TB-free.
Panchayat rule (D3): a village passes when examinations per 1000 >= E and notifications per 1000 <= R; the
panchayat is certified when the share of passing villages is > 0.8. Two versions are modelled because official
texts differ: handbook (E = 50, R = 2) and alternative (E = 30, R = 1). The other four indicators are assumed met
(best case for certification).

## Analyses
A. Empirical (Q1). Reproduce award counts and compare with the reported 2020 counts (differences are explained,
   not forced). Agreement: pairwise Spearman correlation; Bland-Altman mean and 95% limits of
   log(estimate/baseline); quadratic-weighted kappa between single-method tiers; share of districts whose tiers
   differ by method. Method error SDs on the log scale by the Grubbs estimator with robust variances
   ((1.4826 x MAD)^2), negative values set to 0 and flagged. Fragility: share of districts whose award changes
   when each method is dropped, and when the baseline is multiplied by 0.8, 0.9, 1.1 and 1.2.
B. District simulation (Q2). Baseline drawn from the 73 published baselines; true incidence = baseline x
   (1 - d). Direct estimate: incidence x Gamma(shape m/deff, scale deff/m). Indirect: notified share among m
   matched cases ~ Binomial(m, q)/m (0 replaced by 0.5/m); estimate = incidence x q / q_hat. Drug data:
   incidence x lognormal(0, sigma_drug). Extra method error added so that each method's total log-SD equals the
   empirical sigma from A where that exceeds the sampling error. Modelled baseline = baseline x
   lognormal(0, base_sigma), shared by all methods. Grid: d = 0 to 0.90 by 0.05; base_sigma 0, 0.10, 0.20;
   deff 1, 2, 3; q 0.6, 0.8; m = 30 (main). Survey cases needed: smallest m in {30, 50, 75, 100, 150, 200, 300}
   with P(any award | d = 0.10) <= 0.10 and P(no award | d = 0.30) <= 0.10, sampling error only.
C. Panchayat simulation (Q3). Per village, notifications ~ Poisson(pop x incidence x detect / 100,000) and
   examinations ~ Poisson(pop x exam_rate / 1000). Grid: incidence 25, 44, 100, 187, 300 per 100,000; exam_rate
   20, 30, 50, 70 per 1000; detect 0.5, 0.7, 0.9; both versions. Expected certified share at incidence 187
   compared with the reported share (46,118 / Gram Panchayat total).
D. Alternative rules (Q4). District award on the 10th percentile of the supported decline; survey case target
   giving CV <= 10%; panchayat rule on 3-year pooled notifications; process-only panchayat rule (examination
   rate, no notification cap). Same metrics as B and C.

## Primary outcomes
P1. Share of 2020 claimant districts whose award changes when any one method is dropped.
P2. Probability of any award at true decline 10%, and of no award at true decline 30% (main scenario:
    m = 30, deff 2, q 0.8, base_sigma 0.10).
P3. Panchayat certification probability at true incidence 187 and 44 per 100,000, both versions
    (exam_rate 30, detect 0.7).

## Computation
Python 3.14, numpy 2.3.5, scipy 1.16.3; seed 20261128; 10,000 replicates per simulation cell; every script run
with python -I; all reported numbers written by src/run_all.py to outputs/results.json.
