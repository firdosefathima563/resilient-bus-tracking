"""All tunable settings in one place. Values are read from the .env file."""
import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent  # the "backend" folder
load_dotenv(BASE_DIR / ".env")


def _num(name: str, default: float) -> float:
    return float(os.getenv(name, default))


def _path(name: str, default: str) -> Path:
    p = Path(os.getenv(name, default))
    return p if p.is_absolute() else BASE_DIR / p


@dataclass(frozen=True)
class Settings:
    # Resilient mode
    alpha: float = _num("ALPHA", 0.6)
    tau_seconds: float = _num("TAU_SECONDS", 120)
    data_lost_after_seconds: float = _num("DATA_LOST_AFTER_SECONDS", 15)
    offline_after_seconds: float = _num("OFFLINE_AFTER_SECONDS", 600)
    # Data quality
    max_speed_mps: float = _num("MAX_SPEED_MPS", 33)
    max_accuracy_m: float = _num("MAX_ACCURACY_M", 100)
    max_off_route_m: float = _num("MAX_OFF_ROUTE_M", 200)
    arrival_radius_m: float = _num("ARRIVAL_RADIUS_M", 30)
    default_speed_mps: float = _num("DEFAULT_SPEED_MPS", 7)
    # Server
    database_url: str = os.getenv("DATABASE_URL", f"sqlite:///{BASE_DIR / 'bus.db'}")
    model_path: Path = _path("MODEL_PATH", "models_store/best_model.joblib")
    metrics_path: Path = _path("METRICS_PATH", "models_store/metrics.json")
    timezone: str = os.getenv("TIMEZONE", "Asia/Kolkata")
    cors_origins: str = os.getenv("CORS_ORIGINS", "*")
    # Security
    admin_token: str = os.getenv("ADMIN_TOKEN", "change-me-admin-token")
    seed_driver_pin: str = os.getenv("SEED_DRIVER_PIN", "1234")


settings = Settings()
