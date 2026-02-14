"""Clot-Fibrosis Digital Twin — FastAPI Backend.

Research/education prototype. Not clinical decision support.
"""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from .routers.simulation import router as simulation_router

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting Clot-Fibrosis Digital Twin backend")
    # Ensure jobs directory exists
    jobs_dir = Path(__file__).parent.parent / "jobs"
    jobs_dir.mkdir(parents=True, exist_ok=True)
    yield
    logger.info("Shutting down")


app = FastAPI(
    title="Clot-Fibrosis Digital Twin",
    description=(
        "Mechanistic simulation of thrombosis and fibrosis cascades "
        "with structural variant impact modeling. "
        "Research/education prototype — not clinical decision support."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Routes
app.include_router(simulation_router)


@app.get("/health")
async def health():
    return {
        "status": "healthy",
        "service": "clot-fibrosis-digital-twin",
        "version": "1.0.0",
    }


# Serve sample data
sample_data_dir = Path(__file__).parent.parent.parent / "sample_data"
if sample_data_dir.exists():
    app.mount("/sample_data", StaticFiles(directory=str(sample_data_dir)), name="sample_data")
