from pathlib import Path

from sqlalchemy import URL, create_engine, event
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from app.core.paths import ensure_app_directories, get_database_file


def configure_sqlite_connection(dbapi_connection, connection_record) -> None:
    """Configure every SQLite connection used by the application."""

    # Register Unicode-aware case folding.
    dbapi_connection.create_function(
        "casefold",
        1,
        lambda value: value.casefold() if value is not None else None,
        deterministic=True,
    )

    # Enable foreign key constraints.
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()


# Ensure application directories exist before creating the engine.
paths = ensure_app_directories()

# Database connection URL.
database_url = URL.create(
    drivername="sqlite",
    database=str(get_database_file()),
)

# SQLAlchemy engine.
engine = create_engine(
    database_url,
    connect_args={"check_same_thread": False},
    echo=False,
)

# Configure every new SQLite connection.
event.listen(engine, "connect", configure_sqlite_connection)


# Base class for all ORM models.
class Base(DeclarativeBase):
    pass


# Factory for database sessions.
SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    expire_on_commit=False,
)


def initialize_database() -> Path:
    """Initialize the SQLite database file."""

    with engine.connect() as connection:
        connection.exec_driver_sql("SELECT 1")

    return get_database_file()