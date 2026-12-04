# models/

| File | What it is |
|---|---|
| `model.joblib` | The model the API uses: gradient boosting (ADR 2), also trained on long sensor dropouts (ADR 4) |
| `model.json` | Its inputs, labels, threshold for Critical (0.05) and the scikit-learn version it was trained with |
| `first_model.json` | Notes on the first model from notebook 01 (ADR 1). The model file itself is too big for GitHub and is rebuilt by the notebook |

If the installed scikit-learn version differs from the one in `model.json`, the API retrains the model automatically. To retrain by hand, from the project folder: `python -m tools.train` (about a minute; the same data and library versions give the same file, byte for byte).

`model.joblib` is 474,063 bytes (463 KB). The 444 KB in the model comparison (ADR 2) is the same model type trained on the learning patients only; the saved model is also trained on the sensor-dropout copies (ADR 4), so it is a little larger. Both are measured the same way (joblib, compression level 3).

In Docker the image trains its own copy while it is built (`RUN python -m svitals.training` in the `Dockerfile`; `models/` is not copied in), with the same data, seed and choice rule, so it always matches the scikit-learn version installed in the image.
