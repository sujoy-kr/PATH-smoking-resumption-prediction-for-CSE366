# Known limitations

Numbers are in [paper_results.md](paper_results.md).

1. Interview dates are not in the public-use files; wave-window midpoints are used.
2. Changes that began and ended between interviews are invisible.
3. About 20% of eligible baselines have no follow-up interview, and 15–18% of the
   rest are lost before 36 months. Dropout is only weakly predictable from the
   inputs (AUC 0.57–0.61), but loss related to unmeasured factors cannot be ruled out.
4. Evaluation under interval censoring is partly identified: observed risk is a range.
5. Estimates for former and current smokers at the longer horizons are slightly
   above the observed-risk range, for reasons not established.
6. Temporal validation: ranking transfers to later survey waves (ROC-AUC 0.71-0.79),
   absolute risk does not.
7. Discrimination is much weaker for former smokers aged 18-24 (ROC-AUC about 0.64).
8. The model design was refined iteratively on this data; there is no untouched or
   external test set.
9. Survey weights are available for waves 1-2 only, so results are not nationally
   representative.
10. Explanations assume independent inputs.
11. U.S. adults only; not clinical advice; no validated personal confidence.
    Under-18s are not covered.
