from alembic import context
from sqlalchemy import create_engine

from agent_api.config import get_settings
from agent_api.db.engine import to_sqlalchemy_url
from agent_api.db.tables import Base

# DATABASE_URL pode ser sobrescrita (ex.: para gerar migração contra SQLite local).
url = context.get_x_argument(as_dictionary=True).get("url") or to_sqlalchemy_url(
    get_settings().database_url.get_secret_value()
)

with create_engine(url).connect() as connection:
    context.configure(connection=connection, target_metadata=Base.metadata)
    with context.begin_transaction():
        context.run_migrations()
