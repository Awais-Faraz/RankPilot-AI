
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.config import (
    APP_NAME,
    APP_VERSION,
    APP_DESCRIPTION,
)
from app.database import init_db


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Initialize database tables when application starts.
    init_db()
    yield


app = FastAPI(
    title=APP_NAME,
    version=APP_VERSION,
    description=APP_DESCRIPTION,
    lifespan=lifespan,
)


@app.get("/")
def home():
    return {
        "app": APP_NAME,
        "version": APP_VERSION,
        "message": "Welcome to RankPilot AI",
        "docs": "/docs",
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "application": APP_NAME,
    }
