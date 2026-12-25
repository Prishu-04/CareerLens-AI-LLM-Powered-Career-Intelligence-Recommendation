"""Local database operator command. No network import or arbitrary input."""

from careerlens.adapters.outbound.database import engine_for
from careerlens.adapters.outbound.ingestion import publish
from careerlens.adapters.outbound.minilm import local_encoder
from careerlens.config import Settings

if __name__ == "__main__":
    settings = Settings()
    if settings.app_env == "production":
        raise SystemExit("Local synthetic ingestion only")
    with engine_for(settings.database_url).begin() as db:
        count = publish(db, local_encoder())
    print(f"Published {count} synthetic chunks")
