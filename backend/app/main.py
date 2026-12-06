"""Application entry point.  Run with:  uvicorn app.main:app --reload"""
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .config import settings
from .database import Base, SessionLocal, engine
from .predictor import Predictor
from .routers import admin, bus, compare, gps, routes
from .seed import seed_if_empty


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Runs once at startup: create tables, add demo data, load the model."""
    Base.metadata.create_all(engine)
    with SessionLocal() as db:
        seed_if_empty(db)
    app.state.predictor = Predictor(settings.model_path)
    yield


app = FastAPI(title="Resilient Bus Tracking and ToA Prediction", lifespan=lifespan)

# CORS lets the React site (a different address) call this API.
app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in settings.cors_origins.split(",") if o.strip()],
    allow_methods=["*"],
    allow_headers=["*"],
)

for module in (gps, bus, routes, compare, admin):
    app.include_router(module.router)


@app.get("/")
def health():
    return {"status": "ok", "model": app.state.predictor.model_name}
