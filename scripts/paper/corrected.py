"""Fit the study model with each correction switched on or off.

The app's model has both on:
1. Person weights in fitting, matching how the model is evaluated.
2. A survey-wave group never followed into a time period has no data for that
   period's baseline hazard, so it is borrowed from the groups that did observe it.
"""
from path_project.study_training import make_model, oof_calibration


def fit_model(data, features, mapping, config, penalty, tvc_penalty, person_weighted=True, borrow=True):
    """Fit and calibrate."""
    if person_weighted:
        data = data.assign(fit_weight=data['row_weight'])
    model = make_model(features, mapping, config, penalty, tvc_penalty).fit(data, borrow_unobserved=borrow)
    model.shift, model.slope = oof_calibration(data, features, mapping, config, penalty, tvc_penalty, borrow_unobserved=borrow)
    return model
