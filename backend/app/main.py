
import logging

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from app.database.connections import (
    check_mysql,
    check_mongodb
)
from app.routers.auth import router as auth_router
from app.routers import complaints, navigation
from app.routers import complaints, navigation, timetable

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="Smart Campus Management System",
    version="0.1.0"
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router)
app.include_router(complaints.router)
app.include_router(navigation.router)
app.include_router(timetable.router)


@app.get("/")
def root():
    return {"message": "Smart Campus API is running"}


@app.get("/health")
def health():
    return {"status": "healthy"}


@app.get("/health/databases")
def database_health():

    results = {}

    for name, check in [
        ("mysql", check_mysql),
        ("mongodb", check_mongodb)
    ]:
        try:
            check()
            results[name] = "connected"
        except Exception:
            logger.exception("%s connection failed", name)
            results[name] = "disconnected"

    if "disconnected" in results.values():
        raise HTTPException(
            status_code=503,
            detail=results
        )

    return {
        "status": "healthy",
        "databases": results
    }
