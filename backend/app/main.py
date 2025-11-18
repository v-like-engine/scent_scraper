"""
Main FastAPI application for Fragrance Recommender.
"""
import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException
import os

from app.database import init_db, get_db_manager
from app.embeddings import get_embedder
from app.routes import search, recommend, fragrances
from app.schemas import HealthCheck, ErrorResponse

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Application lifespan manager for startup and shutdown events.
    """
    # Startup
    logger.info("Starting Fragrance Recommender API...")

    # Ensure data directory exists
    os.makedirs("./data", exist_ok=True)

    # Initialize database
    database_url = os.getenv("DATABASE_URL", "sqlite:///./data/fragrances.db")
    logger.info(f"Initializing database: {database_url}")
    db_manager = init_db(database_url)
    logger.info("Database initialized successfully")

    # Initialize embeddings model
    logger.info("Loading embeddings model...")
    embedder = get_embedder()
    logger.info(f"Embeddings model loaded: {embedder.model_name}")

    logger.info("Application startup complete")

    yield

    # Shutdown
    logger.info("Shutting down Fragrance Recommender API...")


# Create FastAPI application
app = FastAPI(
    title="Fragrance Recommender API",
    description="API for fragrance recommendation system with scent pyramid analysis",
    version="0.1.0",
    lifespan=lifespan
)


# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://localhost:3001",
        "http://127.0.0.1:3000",
        "http://127.0.0.1:3001",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Custom exception handlers
@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(request: Request, exc: StarletteHTTPException):
    """Handle HTTP exceptions."""
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": exc.detail,
            "status_code": exc.status_code
        }
    )


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    """Handle validation errors."""
    return JSONResponse(
        status_code=422,
        content={
            "error": "Validation error",
            "detail": str(exc),
            "status_code": 422
        }
    )


@app.exception_handler(Exception)
async def general_exception_handler(request: Request, exc: Exception):
    """Handle general exceptions."""
    logger.error(f"Unhandled exception: {str(exc)}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={
            "error": "Internal server error",
            "detail": str(exc),
            "status_code": 500
        }
    )


# Include routers
app.include_router(search.router, prefix="/api/search", tags=["search"])
app.include_router(recommend.router, prefix="/api/recommend", tags=["recommendations"])
app.include_router(fragrances.router, prefix="/api/fragrances", tags=["fragrances"])


# Root endpoint
@app.get("/", summary="Root endpoint")
async def root():
    """
    Root endpoint with API information.
    """
    return {
        "name": "Fragrance Recommender API",
        "version": "0.1.0",
        "status": "running",
        "docs": "/docs",
        "health": "/health"
    }


# Health check endpoint
@app.get("/health", response_model=HealthCheck, summary="Health check")
async def health_check():
    """
    Health check endpoint to verify API status.
    """
    try:
        # Check database connection
        db_manager = get_db_manager()
        db = db_manager.get_session()

        try:
            # Try a simple query
            from app.database import Fragrance
            db.query(Fragrance).first()
            db_status = "connected"
        except Exception as e:
            logger.error(f"Database health check failed: {str(e)}")
            db_status = "error"
        finally:
            db.close()

        # Check embeddings model
        embedder = get_embedder()
        embeddings_model = embedder.model_name

        return HealthCheck(
            status="healthy" if db_status == "connected" else "degraded",
            database=db_status,
            embeddings_model=embeddings_model,
            version="0.1.0"
        )

    except Exception as e:
        logger.error(f"Health check failed: {str(e)}")
        return HealthCheck(
            status="unhealthy",
            database="error",
            embeddings_model="unknown",
            version="0.1.0"
        )


# Request logging middleware
@app.middleware("http")
async def log_requests(request: Request, call_next):
    """Log all requests."""
    logger.info(f"{request.method} {request.url.path}")
    response = await call_next(request)
    logger.info(f"{request.method} {request.url.path} - {response.status_code}")
    return response


if __name__ == "__main__":
    import uvicorn

    # Run the application
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )
