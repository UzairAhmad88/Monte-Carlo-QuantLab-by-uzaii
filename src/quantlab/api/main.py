from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.trustedhost import TrustedHostMiddleware

from quantlab.api.core.config import Settings, settings
from quantlab.api.core.lifecycle import run_shutdown_hooks
from quantlab.api.routes.fx import router as fx_router
from quantlab.api.routes.health import router as health_router
from quantlab.api.routes.instruments import router as instruments_router
from quantlab.api.routes.market_data import import_jobs_router, instrument_obs_router
from quantlab.api.routes.market_data import router as market_data_router


@asynccontextmanager
async def _lifespan(_app: FastAPI) -> AsyncIterator[None]:
    """Run registered shutdown hooks (e.g., DB pool disposal) without startup DB connect."""
    try:
        yield
    finally:
        run_shutdown_hooks()


def create_app(app_settings: Settings | None = None) -> FastAPI:
    cfg = app_settings if app_settings is not None else settings
    application = FastAPI(
        title=f"{cfg.app_name} API",
        version=cfg.api_version,
        debug=cfg.debug,
        lifespan=_lifespan,
    )

    # CORS middleware configured from environment settings (no hard-coded origins).
    application.add_middleware(
        CORSMiddleware,
        allow_origins=cfg.cors_origins,
        allow_credentials=cfg.cors_allow_credentials,
        allow_methods=["GET", "POST"],
        allow_headers=["Authorization", "Content-Type"],
    )

    # Added after CORS so TrustedHostMiddleware runs outermost and rejects invalid Host headers first.
    application.add_middleware(
        TrustedHostMiddleware,
        allowed_hosts=cfg.trusted_hosts,
    )

    application.include_router(health_router)
    application.include_router(instruments_router, prefix=cfg.api_prefix)
    application.include_router(market_data_router, prefix=cfg.api_prefix)
    application.include_router(import_jobs_router, prefix=cfg.api_prefix)
    application.include_router(instrument_obs_router, prefix=cfg.api_prefix)
    application.include_router(fx_router, prefix=cfg.api_prefix)

    @application.get("/")
    def root():
        return {"name": f"{cfg.app_name} API", "docs": "/docs"}

    return application


app = create_app()
