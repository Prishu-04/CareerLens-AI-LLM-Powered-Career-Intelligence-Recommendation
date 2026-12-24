from careerlens.adapters.outbound.catalog import index_roles
from careerlens.adapters.outbound.database import engine_for
from careerlens.adapters.outbound.minilm import local_encoder
from careerlens.config import Settings

if __name__ == "__main__":
    with engine_for(Settings().database_url).begin() as db:
        count = index_roles(db, local_encoder())
        if not count:
            raise SystemExit("No published roles; run migrate and seed first")
    print(f"Indexed {count} active roles")
