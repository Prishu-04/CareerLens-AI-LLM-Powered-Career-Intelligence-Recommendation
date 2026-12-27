"""One-shot migration and explicitly scoped synthetic staging initialization."""

from alembic import command
from alembic.config import Config
from sqlalchemy import text

from careerlens.adapters.outbound.catalog import index_roles
from careerlens.adapters.outbound.database import engine_for
from careerlens.adapters.outbound.ingestion import publish
from careerlens.adapters.outbound.minilm import local_encoder
from careerlens.config import Settings
from careerlens.corpus import generate
from careerlens.seed import seed


def compatible(version: int, extension: str | None) -> bool:
    if not extension or not 160000 <= version < 170000:
        return False
    fields = extension.split(".")
    return len(fields) == 3 and fields[:2] == ["0", "8"] and fields[2].isdigit()


def main() -> None:
    settings = Settings()
    engine = engine_for(settings.database_url)
    if settings.app_env != "production" or engine.url.database != "careerlens_staging":
        raise SystemExit("Expected isolated staging target")
    with engine.connect() as db:
        if not db.scalar(text("SELECT pg_try_advisory_lock(11009)")):
            raise SystemExit("Migration already active")
        version = int(db.scalar(text("SHOW server_version_num")))
        available = db.scalar(
            text("""SELECT coalesce(installed_version,default_version)
            FROM pg_available_extensions WHERE name='vector'""")
        )
        if not compatible(version, available):
            raise SystemExit("Require PostgreSQL 16 with vector 0.8.x")
        db.commit()
        command.upgrade(Config("alembic.ini"), "head")
        with db.begin():
            installed = db.scalar(
                text("SELECT extversion FROM pg_extension WHERE extname='vector'")
            )
            if (
                not compatible(version, installed)
                or db.scalar(text("SELECT version_num FROM alembic_version")) != "009_workspace"
            ):
                raise SystemExit("Unexpected migration or extension version")
            if db.scalar(text("SELECT EXISTS(SELECT 1 FROM source_documents WHERE NOT synthetic)")):
                raise SystemExit("Refusing mixed corpus")
            if not db.scalar(text("SELECT EXISTS(SELECT 1 FROM source_documents)")):
                seed(db, generate())
                encoder = local_encoder()
                if not index_roles(db, encoder) or not publish(db, encoder):
                    raise SystemExit("Synthetic index initialization failed")
            print(f"PostgreSQL {version}, vector {installed}, migration 009_workspace")


if __name__ == "__main__":
    main()
