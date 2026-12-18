import json
import os
import joblib
import pandas as pd

from config import Config
from ai.train_model import train_and_save_model


class IrrigationPredictor:
    """Loads the trained Random Forest pipeline and serves predictions."""

    def __init__(
        self,
        model_path: str = Config.MODEL_PATH,
        metrics_path: str = Config.METRICS_PATH,
    ):
        self.model_path = model_path
        self.metrics_path = metrics_path
        self._pipeline = None

    def _ensure_loaded(self):
        if self._pipeline is None:
            if not os.path.exists(self.model_path):
                train_and_save_model(model_path=self.model_path, metrics_path=self.metrics_path)
            self._pipeline = joblib.load(self.model_path)

    def predict(self, features: dict) -> tuple[str, float]:
        """Return ('Irrigation Required' | 'Irrigation Not Required', confidence_float)."""
        self._ensure_loaded()
        df = pd.DataFrame([features])
        pred_class = int(self._pipeline.predict(df)[0])
        probs = self._pipeline.predict_proba(df)[0]
        confidence = float(probs[pred_class])
        label = "Irrigation Required" if pred_class == 1 else "Irrigation Not Required"
        return label, round(confidence, 4)

    def get_metrics(self) -> dict:
        """Return saved model evaluation metrics."""
        if not os.path.exists(self.metrics_path):
            return train_and_save_model(model_path=self.model_path, metrics_path=self.metrics_path)
        with open(self.metrics_path, "r", encoding="utf-8") as f:
            return json.load(f)
