from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from quantlab.api.core.config import settings


def _get_database_url() -> str:
    if settings.database_url is None or not settings.database_url.get_secret_value().strip():
        raise RuntimeError("DATABASE_URL is not configured.")
    return settings.database_url.get_secret_value()


engine = create_engine(_get_database_url(), pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
