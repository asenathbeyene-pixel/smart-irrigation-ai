"""
Train a Random Forest Classifier for irrigation requirement prediction.

NOTE: When no real agricultural dataset is provided, this script generates a
clearly labeled synthetic demonstration dataset for development and testing.
A model trained on synthetic data is NOT scientifically validated for real
farms. Replace `data/irrigation_demo_dataset.csv` with real agricultural data
and re-run this script for production/research use.
"""

import json
import os
import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
)
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder

from config import Config

NUMERIC_FEATURES = ["soil_moisture", "temperature_c", "humidity_percent", "rainfall_mm"]
CATEGORICAL_FEATURES = ["crop_type", "growth_stage", "soil_type"]
TARGET_COLUMN = "irrigation_required"


def generate_demo_dataset(output_path: str, n_samples: int = 1200, seed: int = 42) -> pd.DataFrame:
    """Generate a synthetic demonstration dataset for development and testing."""
    rng = np.random.default_rng(seed)

    crops = ["Maize", "Wheat", "Tomato", "Potato", "Onion"]
    stages = ["Initial", "Vegetative", "Flowering", "Maturity"]
    soils = ["Sandy", "Loamy", "Clay", "Silty", "Peaty"]

    crop_thresholds = {
        "Maize": 45.0,
        "Wheat": 40.0,
        "Tomato": 52.0,
        "Potato": 50.0,
        "Onion": 48.0,
    }
    soil_retention_offset = {
        "Sandy": 5.0,
        "Loamy": 0.0,
        "Clay": -4.0,
        "Silty": -2.0,
        "Peaty": -3.0,
    }

    rows = []
    for _ in range(n_samples):
        crop = rng.choice(crops)
        stage = rng.choice(stages)
        soil = rng.choice(soils)
        soil_moisture = float(np.round(rng.uniform(12.0, 85.0), 1))
        temperature_c = float(np.round(rng.uniform(12.0, 40.0), 1))
        humidity_percent = float(np.round(rng.uniform(20.0, 92.0), 1))
        rainfall_mm = float(np.round(rng.exponential(4.0), 1))
        if rng.random() < 0.45:
            rainfall_mm = 0.0

        threshold = crop_thresholds[crop] + soil_retention_offset[soil]
        if stage == "Flowering":
            threshold += 4.0
        elif stage == "Maturity":
            threshold -= 5.0

        # Effective moisture score combining soil moisture, rainfall, and evaporative demand
        evap_penalty = max(0.0, (temperature_c - 25.0) * 0.4) - max(0.0, (humidity_percent - 60.0) * 0.1)
        effective_moisture = soil_moisture + (rainfall_mm * 1.2) - evap_penalty
        needs_irrigation = 1 if effective_moisture < threshold else 0

        rows.append(
            {
                "soil_moisture": soil_moisture,
                "temperature_c": temperature_c,
                "humidity_percent": humidity_percent,
                "rainfall_mm": rainfall_mm,
                "crop_type": crop,
                "growth_stage": stage,
                "soil_type": soil,
                "irrigation_required": needs_irrigation,
            }
        )

    df = pd.DataFrame(rows)
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    df.to_csv(output_path, index=False)
    return df


def train_and_save_model(
    dataset_path: str = Config.DATASET_PATH,
    model_path: str = Config.MODEL_PATH,
    metrics_path: str = Config.METRICS_PATH,
) -> dict:
    """Load dataset, preprocess, train Random Forest, evaluate, and save artifacts."""
    if not os.path.exists(dataset_path):
        df = generate_demo_dataset(dataset_path)
    else:
        df = pd.read_csv(dataset_path)

    X = df[NUMERIC_FEATURES + CATEGORICAL_FEATURES]
    y = df[TARGET_COLUMN].astype(int)

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )

    numeric_transformer = Pipeline(
        steps=[("imputer", SimpleImputer(strategy="median"))]
    )
    categorical_transformer = Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="most_frequent")),
            ("onehot", OneHotEncoder(handle_unknown="ignore")),
        ]
    )

    preprocessor = ColumnTransformer(
        transformers=[
            ("num", numeric_transformer, NUMERIC_FEATURES),
            ("cat", categorical_transformer, CATEGORICAL_FEATURES),
        ]
    )

    pipeline = Pipeline(
        steps=[
            ("preprocessor", preprocessor),
            (
                "classifier",
                RandomForestClassifier(
                    n_estimators=120,
                    max_depth=10,
                    random_state=42,
                    class_weight="balanced",
                ),
            ),
        ]
    )

    pipeline.fit(X_train, y_train)
    y_pred = pipeline.predict(X_test)

    metrics = {
        "dataset_type": "Synthetic Demonstration Dataset (Not for real-farm clinical/agronomic validation)",
        "total_samples": int(len(df)),
        "train_samples": int(len(X_train)),
        "test_samples": int(len(X_test)),
        "accuracy": round(float(accuracy_score(y_test, y_pred)), 4),
        "precision": round(float(precision_score(y_test, y_pred, zero_division=0)), 4),
        "recall": round(float(recall_score(y_test, y_pred, zero_division=0)), 4),
        "f1_score": round(float(f1_score(y_test, y_pred, zero_division=0)), 4),
        "confusion_matrix": confusion_matrix(y_test, y_pred).tolist(),
    }

    os.makedirs(os.path.dirname(model_path), exist_ok=True)
    joblib.dump(pipeline, model_path)
    with open(metrics_path, "w", encoding="utf-8") as f:
        json.dump(metrics, f, indent=2)

    return metrics


if __name__ == "__main__":
    results = train_and_save_model()
    print("Model trained successfully. Evaluation metrics:")
    print(json.dumps(results, indent=2))
