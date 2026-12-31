"""Single-admin credentials for local password authentication."""

from alembic import op

revision = "010_admin_auth"
down_revision = "009_workspace"


def upgrade() -> None:
    op.execute("""
    CREATE TABLE admin_credentials (
      username text PRIMARY KEY CHECK(length(username) BETWEEN 1 AND 100),
      password_hash text NOT NULL,
      passkey_hash text,
      must_change_password boolean NOT NULL DEFAULT false,
      failed_attempts integer NOT NULL DEFAULT 0 CHECK(failed_attempts BETWEEN 0 AND 5),
      locked_until timestamptz,
      updated_at timestamptz NOT NULL DEFAULT now());
    """)


def downgrade() -> None:
    op.execute("DROP TABLE admin_credentials")
