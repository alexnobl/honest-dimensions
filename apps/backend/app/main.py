from fastapi import FastAPI

from app.api.v1.health import router as health_router
from app.api.v1.auth import router as auth_router

import app.database.models

app = FastAPI(
    title="HONEST DIMENSIONS API",
    description="An AI-powered enterprise knowledge platform.",
    version="0.1.0",
)


app.include_router(
    health_router,
    prefix="/api/v1",
    tags=["Health"]
)

app.include_router(auth_router, prefix="/api/v1")


@app.get("/")
async def root():
    return {
        "message": "Welcome to HONEST DIMENSIONS API",
        "version": "0.1.0",
    }