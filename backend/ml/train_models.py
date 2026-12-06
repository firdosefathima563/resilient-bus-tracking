"""Train Linear Regression, Random Forest and Gradient Boosting, compare them,
and save the best one.   Run:  python ml/train_models.py
"""
import json
import time

import joblib
import numpy as np
from sklearn.ensemble import GradientBoostingRegressor, RandomForestRegressor
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import GroupKFold, cross_val_score
from sklearn.pipeline import Pipeline

from dataset import (FEATURE_NAMES, TARGET_NAME, build_samples, load_split, settings)
from app.preprocessing import make_scaler


def candidates():
    return {
        "Linear Regression": LinearRegression(),
        "Random Forest": RandomForestRegressor(
            n_estimators=100, min_samples_leaf=20, random_state=42, n_jobs=-1),
        "Gradient Boosting": GradientBoostingRegressor(
            n_estimators=200, max_depth=3, learning_rate=0.08, random_state=42),
    }


def scores(actual, predicted) -> dict:
    return {
        "mae": round(float(mean_absolute_error(actual, predicted)), 2),
        "rmse": round(float(np.sqrt(mean_squared_error(actual, predicted))), 2),
        "r2": round(float(r2_score(actual, predicted)), 4),
    }


def main():
    _, stops, train_df, test_df, history = load_split()
    train = build_samples(train_df, stops, history)
    test = build_samples(test_df, stops, history)
    assert not set(train.trip_id) & set(test.trip_id), "a trip leaked into both sets"
    print(f"Train: {len(train)} samples / {train.trip_id.nunique()} trips")
    print(f"Test : {len(test)} samples / {test.trip_id.nunique()} trips")

    results, fitted = [], {}
    for name, model in candidates().items():
        # The scaler is part of the pipeline, so it is learned from training data only.
        pipe = Pipeline([("scale", make_scaler()), ("model", model)])
        # Choose the winner by cross-validation INSIDE the training trips.
        # The test trips stay unseen, so the reported scores are honest.
        cv = -cross_val_score(pipe, train[FEATURE_NAMES], train[TARGET_NAME],
                              groups=train.trip_id, cv=GroupKFold(3),
                              scoring="neg_mean_absolute_error").mean()
        pipe.fit(train[FEATURE_NAMES], train[TARGET_NAME])
        row = {"name": name, "cv_mae": round(float(cv), 2),
               **scores(test[TARGET_NAME], pipe.predict(test[FEATURE_NAMES]))}
        if hasattr(model, "n_jobs"):
            model.n_jobs = 1  # one-row predictions are faster on a single core
        results.append(row)
        fitted[name] = pipe
        print(f"{name:18s} CV MAE {row['cv_mae']:7.2f}  test MAE {row['mae']:7.2f}  "
              f"RMSE {row['rmse']:7.2f}  R2 {row['r2']:.4f}")

    best = min(results, key=lambda r: r["cv_mae"])["name"]
    settings.model_path.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump({"pipeline": fitted[best], "model_name": best,
                 "feature_names": FEATURE_NAMES}, settings.model_path, compress=3)
    joblib.dump(fitted, settings.model_path.parent / "all_models.joblib", compress=3)
    settings.metrics_path.write_text(json.dumps({
        "best_model": best, "models": results, "units": "seconds",
        "data_note": "Trained and tested on SYNTHETIC data",
        "trained_at": time.strftime("%Y-%m-%d %H:%M")}, indent=2), encoding="utf-8")
    print(f"\nBest model: {best}  ->  saved to {settings.model_path}")
    print("Restart the server so that it loads the new model.")


if __name__ == "__main__":
    main()
