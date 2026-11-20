from sqlalchemy.ext.asyncio import AsyncEngine, async_sessionmaker, create_async_engine


def to_sqlalchemy_url(database_url: str) -> str:
    """Neon/Supabase entregam `postgresql://`; o SQLAlchemy async precisa do driver psycopg."""
    return database_url.replace("postgresql://", "postgresql+psycopg://", 1)


def build_engine(database_url: str) -> AsyncEngine:
    return create_async_engine(to_sqlalchemy_url(database_url), pool_pre_ping=True)


def build_sessionmaker(engine: AsyncEngine) -> async_sessionmaker:  # type: ignore[type-arg]
    return async_sessionmaker(engine, expire_on_commit=False)
