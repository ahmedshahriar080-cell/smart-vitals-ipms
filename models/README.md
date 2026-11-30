# models/

| File | What it is |
|---|---|
| `model.joblib` | The model the API uses: gradient boosting (ADR 2), also trained on long sensor dropouts (ADR 4) |
| `model.json` | Its inputs, labels, threshold for Critical (0.05) and the scikit-learn version it was trained with |
| `first_model.json` | Notes on the first model from notebook 01 (ADR 1). The model file itself is too big for GitHub and is rebuilt by the notebook |

If the installed scikit-learn version differs from the one in `model.json`, the API retrains the model automatically. To retrain by hand: `python -m svitals.training`.
