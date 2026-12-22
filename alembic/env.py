"""Alembic migration environment targeting the ``quantlab`` schema (OD-2.6-02).

Credentials are NEVER hardcoded. Migration URL precedence:
1. ``MIGRATION_DATABASE_URL`` environment variable (preferred: migrator role).
2. ``Settings.database_url`` (development fallback only).
"""

import os
import re
from logging.config import fileConfig

from sqlalchemy import engine_from_config, pool, text

import quantlab.api.db.models  # noqa: F401 - register all ORM tables
from alembic import context
from quantlab.api.core.config import settings
from quantlab.api.db.base import QUANTLAB_SCHEMA, Base

config = context.config
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata


def _resolve_migration_url() -> str:
    env_url = os.getenv("MIGRATION_DATABASE_URL", "").strip()
    if env_url:
        return env_url
    if settings.database_url is not None and settings.database_url.get_secret_value().strip():
        return settings.database_url.get_secret_value().strip()
    raise RuntimeError(
        "No migration database URL configured. Set MIGRATION_DATABASE_URL or DATABASE_URL."
    )


def include_object(object_, name, type_, reflected, compare_to):  # type: ignore[no-untyped-def]
    if type_ == "table":
        return object_.schema == QUANTLAB_SCHEMA
    return True


def run_migrations_offline() -> None:
    url = _resolve_migration_url()
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        version_table_schema=QUANTLAB_SCHEMA,
        include_schemas=True,
        include_object=include_object,
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    section = config.get_section(config.config_ini_section, {})
    section["sqlalchemy.url"] = _resolve_migration_url()
    connectable = engine_from_config(
        section,
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )
    with connectable.connect() as connection:
        set_role = os.getenv("MIGRATION_SET_ROLE", "").strip()
        if set_role:
            if not re.fullmatch(r"[a-z_][a-z0-9_]*", set_role):
                raise ValueError(f"Invalid MIGRATION_SET_ROLE identifier: {set_role!r}")
            connection.execute(text(f"SET ROLE {set_role}"))
            # End SQLAlchemy 2.x autobegin transaction so Alembic's begin_transaction()
            # owns and commits the migration transaction instead of rolling back on exit.
            connection.commit()
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            version_table_schema=QUANTLAB_SCHEMA,
            include_schemas=True,
            include_object=include_object,
        )
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
