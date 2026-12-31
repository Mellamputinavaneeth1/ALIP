import logging
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, HTTPException, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from routes.auth import router as auth_router
from routes.disease import router as disease_router
from routes.weather import router as weather_router
from routes.crop import router as crop_router
from routes.market import router as market_router
from routes.notifications import router as notifications_router
from routes.region_routes import router as region_router
from routes.shipments import router as shipments_router
from config.database import ping_database
from config.settings import settings
from middleware.auth_middleware import get_current_user, require_farmer
from middleware.request_guard import RequestGuard
from services import (
    listing_store, notification_store, schedule, shipment_store, supply_history_service, user_store,
)
from pymongo.errors import PyMongoError

logger = logging.getLogger("uvicorn.error")


@asynccontextmanager
async def lifespan(app: FastAPI):
    if settings.uses_local_storage:
        logger.warning("STORAGE_MODE=local: disease scans are not saved. The rest is in local files")
    else:
        for store in (user_store, listing_store, supply_history_service, notification_store, shipment_store):
            try:
                await store.create_indexes()
            except PyMongoError as error:
                logger.error("Could not create indexes for %s: %s", store.__name__, error)
    async with schedule.running():
        yield


app = FastAPI(
    title="ALIP - AgriLink Intelligence Platform",
    description="AI-Based Agricultural Decision Support System",
    version="1.0.0",
    lifespan=lifespan,
    # The list of all addresses (/docs) is only for development
    openapi_url=None if settings.is_online else "/openapi.json",
)


@app.exception_handler(RequestValidationError)
async def invalid_request_handler(request: Request, error: RequestValidationError):
    # The default reply repeats what was sent, which could include a password.
    problems = [{key: item[key] for key in ("type", "loc", "msg")} for item in error.errors()]
    return JSONResponse(status_code=422, content={"detail": problems})


@app.exception_handler(PyMongoError)
async def database_error_handler(request: Request, error: PyMongoError):
    logger.error("Database error on %s: %s", request.url.path, error)
    return JSONResponse(
        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        content={"detail": "Database connection unavailable"},
    )

app.add_middleware(RequestGuard)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins,
    allow_methods=["GET", "POST", "PATCH"],
    allow_headers=["Authorization", "Content-Type"],
)

# Who can use what. Everything needs a login except "/", "/health/database",
# "/auth/register" and "/auth/login". The market and region routes are open to
# both roles unless the route itself says require_broker.
farmers_only = [Depends(require_farmer)]
logged_in = [Depends(get_current_user)]

app.include_router(auth_router)
app.include_router(disease_router, dependencies=farmers_only)
app.include_router(weather_router, dependencies=farmers_only)
app.include_router(crop_router, dependencies=farmers_only)
app.include_router(market_router, dependencies=logged_in)
app.include_router(shipments_router, dependencies=logged_in)
app.include_router(notifications_router, dependencies=logged_in)
app.include_router(region_router, prefix="/market", tags=["regions"], dependencies=logged_in)

@app.get("/")
async def root():
    return {
        "message": "Welcome to ALIP API",
        "status": "running",
        "demo": settings.demo_data,  # the website then shows a "Demo data" bar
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
