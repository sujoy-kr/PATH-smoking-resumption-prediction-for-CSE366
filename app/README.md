# Reclaim: the app

```bash
.venv/bin/python run_app.py
```

Open http://127.0.0.1:8501. Setup is in the [main README](../README.md#run). No API keys are needed.

## Assessment and results

- Four profile questions choose the model (former, current or never-established
  smoker); the question list adapts to that model.
- Partial answers are accepted, but a personalized estimate needs at least 75% of
  the model's inputs (and, for former smokers, the time since the last cigarette).
  "Not sure" counts as unanswered. With fewer, no probability is shown.
- No result is shown for under-18s, profiles that cannot be routed, or
  contradictory answers. Unknown profile answers give a conditional estimate.
- Each result shows cumulative probabilities at 12/18/24/36/48/60 months with 95%
  uncertainty ranges, a 36-month relative risk level, exact Shapley contributions
  and held-out evidence.
- Editing any answer removes the previous result.
- The layout adapts to small screens; CSS respects reduced-motion preferences. The
  deployment toolbar is disabled in `.streamlit/config.toml`. This is a local app.

Only model resources use the shared resource cache. Answers and the current result
remain in session memory, without files, external calls or shared answer caches.
Fictional examples are labeled.

## Verification

```bash
.venv/bin/python -m pytest tests/test_app.py -q -p no:cacheprovider
.venv/bin/python scripts/verify_runtime.py
```
