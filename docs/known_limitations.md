# Known limitations

Details and numbers are in [study_protocol.md](study_protocol.md).

1. Interview dates are not in the public-use files; wave-window midpoints are used.
2. Changes that began and ended between interviews are invisible.
3. Attrition after the first follow-up interview may be informative.
4. Evaluation under interval censoring is partly identified: observed risk is a range.
5. For former and current smokers, mean estimates at the longer horizons sit above
   the observed-risk range, so absolute percentages may be somewhat high. The cause
   is unresolved.
6. The current-smoker model discriminates only moderately (ROC-AUC about 0.78), and
   its "stopping" event can be temporary.
7. Explanations assume independent inputs.
8. The sample is unweighted and U.S.-only; not clinical advice; no validated
   personal confidence.
9. Under-18s are not covered (no minors in the adult PATH files).
10. Hashes in the manifest detect accidental corruption only. The model is plain
    JSON, so loading it cannot execute code.
