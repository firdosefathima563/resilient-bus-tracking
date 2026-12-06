@echo off
cd /d "%~dp0backend"
if not exist .venv ( python -m venv .venv )
if not exist .env ( copy .env.example .env )
.venv\Scripts\python -m pip install -r requirements.txt || goto :fail
if not exist models_store\best_model.joblib (
  .venv\Scripts\python ml\generate_training_data.py || goto :fail
  .venv\Scripts\python ml\train_models.py || goto :fail
  .venv\Scripts\python ml\evaluate.py || goto :fail
)
echo.
echo Open http://127.0.0.1:8000/docs in your browser. Keep this window open.
.venv\Scripts\python -m uvicorn app.main:app --reload
:fail
pause
