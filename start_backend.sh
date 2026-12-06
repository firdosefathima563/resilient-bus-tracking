#!/usr/bin/env bash
set -e
cd "$(dirname "$0")/backend"
[ -d .venv ] || python3 -m venv .venv
[ -f .env ] || cp .env.example .env
.venv/bin/python -m pip install -r requirements.txt
if [ ! -f models_store/best_model.joblib ]; then
  .venv/bin/python ml/generate_training_data.py
  .venv/bin/python ml/train_models.py
  .venv/bin/python ml/evaluate.py
fi
echo "Open http://127.0.0.1:8000/docs in your browser. Keep this window open."
.venv/bin/python -m uvicorn app.main:app --reload
