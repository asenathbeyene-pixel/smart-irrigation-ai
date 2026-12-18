import os
from datetime import timedelta

BASE_DIR = os.path.abspath(os.path.dirname(__file__))


def _get_or_create_secret_key() -> str:
    """Use SECRET_KEY env var if set, otherwise persist a dev key in instance/.secret_key."""
    env_key = os.environ.get("SECRET_KEY")
    if env_key:
        return env_key
    secret_file = os.path.join(BASE_DIR, "instance", ".secret_key")
    os.makedirs(os.path.dirname(secret_file), exist_ok=True)
    if os.path.exists(secret_file):
        with open(secret_file, "r", encoding="utf-8") as f:
            key = f.read().strip()
            if key:
                return key
    key = os.urandom(32).hex()
    with open(secret_file, "w", encoding="utf-8") as f:
        f.write(key)
    return key


class Config:
    """Base application configuration."""

    SECRET_KEY = _get_or_create_secret_key()
    SQLALCHEMY_DATABASE_URI = os.environ.get(
        "DATABASE_URL"
    ) or f"sqlite:///{os.path.join(BASE_DIR, 'instance', 'irrigation.db')}"
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    WTF_CSRF_ENABLED = True
    PERMANENT_SESSION_LIFETIME = timedelta(hours=8)
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = os.environ.get("SESSION_COOKIE_SECURE", "false").lower() == "true"

    MODEL_PATH = os.path.join(BASE_DIR, "ai", "saved_models", "irrigation_rf_model.joblib")
    PREPROCESSOR_PATH = os.path.join(BASE_DIR, "ai", "saved_models", "preprocessor.joblib")
    METRICS_PATH = os.path.join(BASE_DIR, "ai", "saved_models", "metrics.json")
    DATASET_PATH = os.path.join(BASE_DIR, "data", "irrigation_demo_dataset.csv")


class TestingConfig(Config):
    """Configuration for automated tests."""

    TESTING = True
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    WTF_CSRF_ENABLED = False
    SECRET_KEY = "test-secret-key-not-for-production"
