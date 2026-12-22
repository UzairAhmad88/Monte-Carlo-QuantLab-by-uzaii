"""SQLAlchemy 2.x declarative base and metadata conventions for ``quantlab`` schema."""

from sqlalchemy import MetaData
from sqlalchemy.orm import DeclarativeBase

QUANTLAB_SCHEMA = "quantlab"

NAMING_CONVENTION: dict[str, str] = {
    "ix": "ix_%(table_name)s_%(column_0_N_name)s",
    "uq": "uq_%(table_name)s_%(column_0_N_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}


class Base(DeclarativeBase):
    """Shared declarative base bound to the dedicated ``quantlab`` schema (OD-2.6-02)."""

    metadata = MetaData(schema=QUANTLAB_SCHEMA, naming_convention=NAMING_CONVENTION)
