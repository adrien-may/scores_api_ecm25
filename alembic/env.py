import os
import pathlib
import sys
from logging.config import fileConfig
from sqlalchemy import engine_from_config, pool
from alembic import context

# Alembic Config
config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# Ensure project root on sys.path (parent of alembic/)
PROJECT_ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

def _sync_driver(url: str) -> str:
    """Convert async driver URL to sync variant for Alembic.

    postgresql+asyncpg -> postgresql+psycopg
    sqlite+aiosqlite   -> sqlite
    """
    if not url:
        return url
    if "+asyncpg" in url:
        url = url.replace("+asyncpg", "+psycopg")
    if "+aiosqlite" in url:
        url = url.replace("+aiosqlite", "")
    return url

# Prefer explicit migration URL if set
sync_url = _sync_driver(config.get_main_option('sqlalchemy.url'))
if any(tag in sync_url for tag in ("+asyncpg", "+aiosqlite")):
    raise RuntimeError(
        f"Could not derive synchronous driver from URL '{raw_url}'. Provide SCORES_MIGRATION_DATABASE_URL with sync driver (e.g. postgresql+psycopg)."
    )
config.set_main_option('sqlalchemy.url', sync_url)

# Import models only after path + URL setup
from src.models import Base  # type: ignore
target_metadata = Base.metadata


def run_migrations_offline() -> None:
    """Run migrations in 'offline' mode.

    This configures the context with just a URL
    and not an Engine, though an Engine is acceptable
    here as well.  By skipping the Engine creation
    we don't even need a DBAPI to be available.

    Calls to context.execute() here emit the given string to the
    script output.

    """
    url = config.get_main_option("sqlalchemy.url")
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Run migrations in 'online' mode.

    In this scenario we need to create an Engine
    and associate a connection with the context.

    """
    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    with connectable.connect() as connection:
        context.configure(
            connection=connection, target_metadata=target_metadata
        )

        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
