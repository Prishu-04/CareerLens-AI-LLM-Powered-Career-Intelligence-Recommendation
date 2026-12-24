from alembic import context

from careerlens.adapters.outbound.database import engine_for
from careerlens.config import Settings

engine = engine_for(Settings().database_url)
with engine.connect() as connection:
    context.configure(connection=connection, transaction_per_migration=True)
    with context.begin_transaction():
        context.run_migrations()
engine.dispose()
