"""Shows how the three machine learning models performed."""
import json

from fastapi import APIRouter

from ..config import settings

router = APIRouter(prefix="/api", tags=["models"])


@router.get("/models/compare")
def compare_models():
    """Reads the metrics file written by the training script (Stage 2)."""
    empty = {"available": False, "best_model": None, "models": [],
             "message": "No metrics yet. Train the models first."}
    try:
        data = json.loads(settings.metrics_path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return empty
    try:  # written by ml/evaluate.py
        gaps = json.loads((settings.metrics_path.parent / "gap_summary.json")
                          .read_text(encoding="utf-8"))
    except (OSError, ValueError):
        gaps = []
    return {"available": True, **data, "gaps": gaps}
