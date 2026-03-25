from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from sana.config import settings
from sana.database import Base, engine


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: configure logging, create tables, start scheduler
    from sana.logging_config import setup_logging

    setup_logging()

    import sana.models  # noqa: F401 — ensure all models are registered
    Base.metadata.create_all(bind=engine)
    from sana.tasks.scheduler import start_scheduler

    scheduler = start_scheduler()
    yield
    # Shutdown
    scheduler.shutdown(wait=False)


def create_app() -> FastAPI:
    app = FastAPI(
        title="SANA",
        description="Personal Quantitative Trading System",
        version="0.1.0",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Register routers
    from sana.api.routers import (
        data_sources,
        dashboard,
        indicators,
        settings as settings_router,
        signals,
        strategies,
        tickers,
    )

    app.include_router(data_sources.router, prefix=settings.api_prefix)
    app.include_router(tickers.router, prefix=settings.api_prefix)
    app.include_router(indicators.router, prefix=settings.api_prefix)
    app.include_router(strategies.router, prefix=settings.api_prefix)
    app.include_router(signals.router, prefix=settings.api_prefix)
    app.include_router(settings_router.router, prefix=settings.api_prefix)
    app.include_router(dashboard.router, prefix=settings.api_prefix)

    @app.get("/health")
    def health():
        return {"status": "ok"}

    return app


app = create_app()
