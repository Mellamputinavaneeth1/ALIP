import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request, status
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from routes.auth import router as auth_router
from routes.disease import router as disease_router
from routes.weather import router as weather_router
from routes.crop import router as crop_router
from routes.market import router as market_router
from routes.notifications import router as notifications_router
from routes.region_routes import router as region_router    
from config.database import ping_database
from config.settings import settings
from services.supply_history_service import create_indexes
from pymongo.errors import PyMongoError

logger = logging.getLogger("uvicorn.error")


@asynccontextmanager
async def lifespan(app: FastAPI):
    if settings.uses_local_storage:
        logger.warning("STORAGE_MODE=local: only users and listings are saved, in local files")
    else:
        try:
            await create_indexes()
        except PyMongoError as error:
            logger.error("Could not create database indexes: %s", error)
    yield


app = FastAPI(
    title="ALIP - AgriLink Intelligence Platform",
    description="AI-Based Agricultural Decision Support System",
    version="1.0.0",
    lifespan=lifespan,
)


@app.exception_handler(PyMongoError)
async def database_error_handler(request: Request, error: PyMongoError):
    logger.error("Database error on %s: %s", request.url.path, error)
    return JSONResponse(
        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        content={"detail": "Database connection unavailable"},
    )

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(auth_router)
app.include_router(disease_router)
app.include_router(weather_router)
app.include_router(crop_router)
app.include_router(market_router)
app.include_router(notifications_router)
app.include_router(region_router, prefix="/market",
                   tags=["regions"])

@app.get("/")
async def root():
    return {
        "message": "Welcome to ALIP API",
        "status": "running"
    }

@app.get("/health/database")
async def database_health():
    if settings.uses_local_storage:
        return {"database": "local files"}
    try:
        await ping_database()
        return {"database": "connected"}
    except PyMongoError:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database connection unavailable"
        ) from None
