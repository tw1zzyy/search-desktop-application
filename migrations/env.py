
from logging.config import fileConfig
from pathlib import Path
import sys

from alembic import context


# Add the project root to Python path
PROJECT_ROOT = Path(__file__).resolve().parents[1]

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


# Import database configuration and ORM models
from app.core.database import Base, engine
import app.models  # noqa: F401


# Alembic Config object
config = context.config


# Configure Python logging
if config.config_file_name is not None:
    fileConfig(config.config_file_name)


# SQLAlchemy metadata for autogenerate
target_metadata = Base.metadata


def run_migrations_offline() -> None:
    """Run migrations without a database connection."""

    database_url = engine.url.render_as_string(
        hide_password=False,
    )

    context.configure(
        url=database_url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        compare_type=True,
        compare_server_default=True,
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Run migrations with a database connection."""

    with engine.connect() as connection:
        # SQLite cannot rebuild a referenced parent table while FK checks are
        # enabled. Disable checks only for the migration transaction, then
        # restore them and verify referential integrity.
        connection.exec_driver_sql("PRAGMA foreign_keys=OFF")
        connection.commit()
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            compare_type=True,
            compare_server_default=True,
        )

        with context.begin_transaction():
            context.run_migrations()
        connection.commit()

        connection.exec_driver_sql("PRAGMA foreign_keys=ON")
        connection.commit()
        violations = connection.exec_driver_sql("PRAGMA foreign_key_check").fetchall()
        if violations:
            raise RuntimeError(f"SQLite foreign key violations after migration: {violations}")


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
