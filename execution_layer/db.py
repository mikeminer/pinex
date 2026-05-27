import os
from collections.abc import Generator

from sqlalchemy import create_engine, inspect, text
from sqlalchemy.engine import Engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker
from sqlalchemy.pool import NullPool

from execution_layer.settings import get_settings


class DatabaseUnavailable(RuntimeError):
    pass


def normalize_database_url(url: str) -> str:
    if url.startswith("postgres://"):
        return url.replace("postgres://", "postgresql+psycopg://", 1)
    if url.startswith("postgresql://") and "+psycopg" not in url:
        return url.replace("postgresql://", "postgresql+psycopg://", 1)
    return url


settings = get_settings()
database_url = normalize_database_url(settings.database_url) if settings.database_url else None
connect_args = {"check_same_thread": False} if database_url and database_url.startswith("sqlite") else {}
engine_kwargs = {"connect_args": connect_args, "pool_pre_ping": True}
if database_url and not database_url.startswith("sqlite") and os.getenv("VERCEL") == "1":
    engine_kwargs["poolclass"] = NullPool

engine: Engine | None = (
    create_engine(database_url, **engine_kwargs) if database_url else None
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine) if engine is not None else None


class Base(DeclarativeBase):
    pass


def init_db() -> None:
    if engine is None:
        return
    import execution_layer.models  # noqa: F401

    Base.metadata.create_all(bind=engine)
    ensure_schema()


def ensure_schema() -> None:
    if engine is None or database_url is None:
        return
    inspector = inspect(engine)
    if "tenants" not in inspector.get_table_names():
        return
    tenant_columns = {column["name"] for column in inspector.get_columns("tenants")}
    if "plan_expires_at" not in tenant_columns:
        column_type = "TIMESTAMP WITH TIME ZONE" if not database_url.startswith("sqlite") else "DATETIME"
        with engine.begin() as connection:
            connection.execute(text(f"ALTER TABLE tenants ADD COLUMN plan_expires_at {column_type}"))
    if "owner_wallet_address" not in tenant_columns:
        with engine.begin() as connection:
            connection.execute(text("ALTER TABLE tenants ADD COLUMN owner_wallet_address VARCHAR(64)"))


def get_db() -> Generator:
    if SessionLocal is None:
        raise DatabaseUnavailable("DATABASE_URL is not configured")
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def database_health() -> dict[str, object]:
    if engine is None or database_url is None:
        return {
            "configured": False,
            "reachable": False,
            "driver": None,
            "detail": "DATABASE_URL is not configured",
        }
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        return {
            "configured": True,
            "reachable": True,
            "driver": engine.url.drivername,
            "detail": "ok",
        }
    except Exception as exc:
        return {
            "configured": True,
            "reachable": False,
            "driver": engine.url.drivername,
            "detail": str(exc),
        }
