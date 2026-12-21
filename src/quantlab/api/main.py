from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.trustedhost import TrustedHostMiddleware

from quantlab.api.core.config import Settings, settings
from quantlab.api.routes.health import router as health_router
from quantlab.api.routes.instruments import router as instruments_router


def create_app(app_settings: Settings | None = None) -> FastAPI:
    cfg = app_settings if app_settings is not None else settings
    application = FastAPI(
        title=f"{cfg.app_name} API",
        version=cfg.api_version,
        debug=cfg.debug,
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

    @application.get("/")
    def root():
        return {"name": f"{cfg.app_name} API", "docs": "/docs"}

    return application


app = create_app()
