# Study protocol and results (v1)

Three population models covering any adult, fitted on PATH Study adult files, waves 1–8.
Reproduce with `scripts/train.py`, or `scripts/refit.py` to refit with the recorded input
choices; verify with `scripts/verify_study.py --rebuild-cohort`.

## Design
| Item | Choice |
|---|---|
| Populations | Former smokers (return to smoking), current smokers (stopping), adults with fewer than 100 lifetime cigarettes (becoming a regular smoker); one model each |
| Inputs | 29 candidates: demographics, nicotine and tobacco use, household exposure, mental and physical health, alcohol, smoking history, plus (current smokers) cigarettes per day, time to first cigarette, quit attempts and plans, self-rated addiction. A core set is always included; other groups are added greedily only if they raise held-out likelihood by at least 0.0005. The app asks only for the selected ones |
| Rows | One row per **state entry** (first interview, or after leaving and re-entering a state, or after a skipped wave). Unbroken stays contribute only the entry interview, because later interviews of the same stretch are survivor-biased |
| Follow-up | At least one follow-up interview; later attendance never affects inclusion |
| Likelihood | Interval-censored: an event is known only to lie between two interviews |
| Baseline hazard | Flexible, stratified by baseline wave group (survey period), shared covariate effects; new app users get the average over periods. A period that a wave group was never followed into takes the average of the groups that were |
| Effects over time | Time-varying effects (shrunk toward proportional hazards) are candidates; chosen by validation (selected for never-smokers only) |
| Numeric inputs | Piecewise-linear terms on the log scale |
| Split | By participant: 60% train, 15% selection, 10% calibration, 15% test |
| Weights | Every person counts once, both in the final fit and in evaluation (people with several rows have much higher event rates among former and current smokers) |
| Evaluation | Each horizon is scored only on baseline waves that can be followed that long |
| Calibration | Shift and slope fitted on 5-fold out-of-fold predictions (folds by person) |
| Uncertainty ranges | 100 bootstrap refits per model (participant-level resampling); the app shows the 2.5–97.5 percentile range for the probability and every horizon |
| Subgroups | Sex, age group and education reported (below) |
| Survey weights | Weighted sensitivity check, limited to baseline waves 1–2: the supplied PATH files contain weights only for those waves |

## Data
| Population | People | Baseline rows | Events | Inputs selected | Horizons shown |
|---|---|---|---|---|---|
| Former smokers → return to smoking | 10,412 | 11,917 | 3,068 | 12 (11 groups) | 12, 18, 24, 36, 48, 60 |
| Current smokers → stopping | 14,258 | 16,341 | 5,837 | 14 (12 groups) | 12, 18, 24, 36, 48, 60 |
| <100 cigarettes → becoming a regular smoker | 28,604 | 29,803 | 2,110 | 17 (11 groups) | 12, 18, 24, 36, 48, 60 |

## Input selection
| Population | Added input groups (by validation) | Validation log-likelihood: core inputs → final |
|---|---|---|
| Former smokers → return to smoking | smoking_history, home_rules, social | -0.7294 → -0.7233 |
| Current smokers → stopping | dependence, smoking_duration, quit_behaviour, addiction, home_rules | -1.1209 → -1.0646 |
| <100 cigarettes → becoming a regular smoker | alcohol, home_rules, sex, other_tobacco | -0.3022 → -0.2961 |

## Held-out results (test participants)

The model design was refined over several rounds on this dataset, including earlier
looks at test performance, so these results are not from an untouched test set and
may be somewhat optimistic. [paper_results.md](paper_results.md) adds model
comparisons, temporal validation and attrition.

| Model | Months | ROC-AUC (95%) | Brier model vs no inputs | Mean estimate | Observed-risk range | Inside |
|---|---|---|---|---|---|---|
| Former smokers → return to smoking | 12 | 0.776 (0.722–0.829) | 0.0493 vs 0.0531 | 14.7% | 3.4–18.0% | yes |
| Former smokers → return to smoking | 18 | 0.833 (0.805–0.859) | 0.0847 vs 0.0953 | 18.0% | 10.8–20.1% | yes |
| Former smokers → return to smoking | 24 | 0.830 (0.806–0.852) | 0.1079 vs 0.1296 | 21.0% | 15.7–21.5% | yes |
| Former smokers → return to smoking | 36 | 0.840 (0.820–0.863) | 0.1196 vs 0.1488 | 23.8% | 19.4–23.3% | **no** |
| Former smokers → return to smoking | 48 | 0.834 (0.807–0.854) | 0.1314 vs 0.1653 | 25.8% | 23.0–25.0% | **no** |
| Former smokers → return to smoking | 60 | 0.838 (0.811–0.862) | 0.1341 vs 0.1702 | 26.8% | 24.3–25.6% | **no** |
| Current smokers → stopping | 12 | 0.659 (0.616–0.705) | 0.0654 vs 0.0709 | 13.8% | 6.1–18.7% | yes |
| Current smokers → stopping | 18 | 0.746 (0.720–0.775) | 0.0885 vs 0.0988 | 18.5% | 10.0–20.6% | yes |
| Current smokers → stopping | 24 | 0.740 (0.711–0.768) | 0.1217 vs 0.1441 | 22.1% | 16.6–25.0% | yes |
| Current smokers → stopping | 36 | 0.760 (0.729–0.786) | 0.1311 vs 0.1533 | 27.8% | 19.0–26.2% | **no** |
| Current smokers → stopping | 48 | 0.753 (0.726–0.776) | 0.1530 vs 0.1808 | 32.3% | 24.8–31.5% | **no** |
| Current smokers → stopping | 60 | 0.770 (0.746–0.797) | 0.1597 vs 0.1916 | 37.6% | 28.5–33.4% | **no** |
| <100 cigarettes → becoming a regular smoker | 12 | 0.899 (0.867–0.924) | 0.0197 vs 0.0219 | 3.4% | 2.3–4.9% | yes |
| <100 cigarettes → becoming a regular smoker | 18 | 0.862 (0.829–0.889) | 0.0255 vs 0.0284 | 4.3% | 3.0–5.4% | yes |
| <100 cigarettes → becoming a regular smoker | 24 | 0.835 (0.807–0.860) | 0.0422 vs 0.0476 | 5.6% | 5.1–6.7% | yes |
| <100 cigarettes → becoming a regular smoker | 36 | 0.797 (0.765–0.831) | 0.0517 vs 0.0584 | 7.1% | 6.3–7.6% | yes |
| <100 cigarettes → becoming a regular smoker | 48 | 0.788 (0.761–0.817) | 0.0618 vs 0.0702 | 8.0% | 7.6–8.1% | yes |
| <100 cigarettes → becoming a regular smoker | 60 | 0.793 (0.763–0.820) | 0.0649 vs 0.0738 | 8.5% | 8.0–8.3% | **no** |

Held-out log-likelihood per person (model vs no inputs): former -0.680 vs -0.773; current -1.041 vs -1.125; never -0.303 vs -0.337.

## Calibration: what is and is not established
- **Likelihood-based** (proper under interval censoring): the log-hazard shift each model would still need on the test sample is small (former -0.03, current -0.08, never +0.03).
- **Observed-risk range** (Kaplan–Meier by baseline wave, each return placed at the end or start of its interview interval), mean estimate at 36 months: former 23.8% against 19.4–23.3%; current 27.8% against 19.0–26.2%; never 7.1% against 6.3–7.6%. For former and current smokers the longer horizons remain slightly above the range; the cause of this remaining gap is unresolved.

## Uncertainty ranges
- Former smokers → return to smoking: mean 95% range width at 36 months 10.3 percentage points
- Current smokers → stopping: mean 95% range width at 36 months 9.2 percentage points
- <100 cigarettes → becoming a regular smoker: mean 95% range width at 36 months 4.1 percentage points

They reflect sampling uncertainty of the fitted model only (not individual outcome randomness or model misspecification).

## Subgroups (ROC-AUC at 36 months, test participants; groups under 150 people omitted)
- Former smokers → return to smoking: sex: AUC 0.83–0.85 across 2 groups; age: AUC 0.64–0.96 across 6 groups; education: AUC 0.81–0.85 across 3 groups
- Current smokers → stopping: sex: AUC 0.76–0.76 across 2 groups; age: AUC 0.68–0.80 across 5 groups; education: AUC 0.73–0.76 across 5 groups
- <100 cigarettes → becoming a regular smoker: sex: AUC 0.78–0.82 across 2 groups; age: AUC 0.73–0.91 across 6 groups; education: AUC 0.74–0.87 across 4 groups

Calibration against the observed-risk range by subgroup is in `reports/v1/results.json` (`subgroups_at_default_horizon`).

## Survey-weighted sensitivity (36 months)
- Former smokers → return to smoking: 828 test people with wave 1–2 baselines; weighted ROC-AUC 0.916; weighted mean estimate 12.9% vs observed range 8.9–10.5%
- Current smokers → stopping: 1,592 test people with wave 1–2 baselines; weighted ROC-AUC 0.763; weighted mean estimate 23.5% vs observed range 17.8–23.1%
- <100 cigarettes → becoming a regular smoker: 2,147 test people with wave 1–2 baselines; weighted ROC-AUC 0.822; weighted mean estimate 7.4% vs observed range 3.9–4.4%

Cross-sectional adult weights of baseline waves 1–2 only; attrition is handled by IPCW, not weights, so this is a sensitivity check, not a national estimate. Weights for waves 3–8 would have to be added from the full PATH release.

## Reproducibility
Retraining on another operating system can differ: one never-smoker input group has a selection gain (0.00048) right at the 0.0005 threshold, and was dropped in a Windows retrain. `scripts/refit.py` keeps the recorded choices.

## Limitations
- Estimates for former and current smokers at the longer horizons are slightly high (above).
- Absolute risk did not transfer to later survey waves in temporal validation, although ranking did.
- Current-smoker discrimination is moderate (ROC-AUC about 0.76); "stopping" can be temporary.
- Interview dates are unavailable (wave midpoints); snapshot statuses miss short episodes.
- Attrition after the first follow-up may be informative; explanations assume independent inputs and are exact over input groups.
- Unweighted U.S. adult sample (weighted check only for waves 1–2); no validated personal confidence; not clinical advice; under-18s not covered.
