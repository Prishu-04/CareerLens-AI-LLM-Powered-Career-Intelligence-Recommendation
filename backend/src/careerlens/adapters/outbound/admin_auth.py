"""Single-admin password authentication and passkey-gated password changes."""

from base64 import urlsafe_b64decode, urlsafe_b64encode
from hashlib import pbkdf2_hmac
from hmac import compare_digest
from secrets import token_bytes

from sqlalchemy import Engine, text

from careerlens.config import Settings

ITERATIONS = 600_000
ISSUER = "careerlens:password"


def _encode(secret: str) -> str:
    salt = token_bytes(16)
    digest = pbkdf2_hmac("sha256", secret.encode(), salt, ITERATIONS)
    return "$".join(
        (
            "pbkdf2-sha256",
            str(ITERATIONS),
            urlsafe_b64encode(salt).decode().rstrip("="),
            urlsafe_b64encode(digest).decode().rstrip("="),
        )
    )


def _verify(secret: str, stored: str | None) -> bool:
    try:
        algorithm, rounds, encoded_salt, encoded_digest = (stored or "").split("$")
        if algorithm != "pbkdf2-sha256" or int(rounds) < 100_000:
            return False
        salt = urlsafe_b64decode(encoded_salt + "=" * (-len(encoded_salt) % 4))
        expected = urlsafe_b64decode(encoded_digest + "=" * (-len(encoded_digest) % 4))
        actual = pbkdf2_hmac("sha256", secret.encode(), salt, int(rounds))
        return compare_digest(actual, expected)
    except (ValueError, TypeError):
        return False


class AdminPasswordAuth:
    issuer = ISSUER

    def __init__(self, engine: Engine, settings: Settings):
        self.engine = engine
        self.settings = settings
        self._initial_hash = _encode(settings.admin_password.get_secret_value())
        passkey = settings.admin_passkey.get_secret_value()
        self._initial_passkey_hash = _encode(passkey) if passkey else None

    def _initialize(self) -> None:
        with self.engine.begin() as connection:
            connection.execute(
                text("""INSERT INTO admin_credentials(username,password_hash,passkey_hash)
                VALUES(:username,:password,:passkey) ON CONFLICT(username) DO NOTHING"""),
                dict(
                    username=self.settings.admin_username,
                    password=self._initial_hash,
                    passkey=self._initial_passkey_hash,
                ),
            )
            if self._initial_passkey_hash:
                connection.execute(
                    text("""UPDATE admin_credentials SET passkey_hash=:passkey
                    WHERE username=:username AND passkey_hash IS NULL"""),
                    dict(username=self.settings.admin_username, passkey=self._initial_passkey_hash),
                )

    def authenticate(self, username: str, password: str) -> bool | None:
        self._initialize()
        with self.engine.begin() as connection:
            row = connection.execute(
                text("""SELECT password_hash,failed_attempts,locked_until,must_change_password
                FROM admin_credentials WHERE username=:username FOR UPDATE"""),
                {"username": username},
            ).first()
            if not row:
                _verify(password, self._initial_hash)
                return None
            if row.locked_until and connection.scalar(
                text("SELECT :until>clock_timestamp()"), {"until": row.locked_until}
            ):
                _verify(password, row.password_hash)
                return None
            if not _verify(password, row.password_hash):
                failures = row.failed_attempts + 1
                connection.execute(
                    text("""UPDATE admin_credentials SET failed_attempts=LEAST(5,:failures),
                    locked_until=CASE WHEN :failures>=5
                      THEN clock_timestamp()+interval '10 minutes' ELSE locked_until END
                    WHERE username=:username"""),
                    dict(username=username, failures=failures),
                )
                return None
            connection.execute(
                text("""UPDATE admin_credentials SET failed_attempts=0,locked_until=NULL
                WHERE username=:username"""),
                {"username": username},
            )
            return bool(row.must_change_password)

    def change_password(self, passkey: str, password: str) -> bool:
        with self.engine.begin() as connection:
            row = connection.execute(
                text("""SELECT passkey_hash,failed_attempts,locked_until FROM admin_credentials
                WHERE username=:username FOR UPDATE"""),
                {"username": self.settings.admin_username},
            ).first()
            if not row or not row.passkey_hash:
                return False
            if row.locked_until and connection.scalar(
                text("SELECT :until>clock_timestamp()"), {"until": row.locked_until}
            ):
                _verify(passkey, row.passkey_hash)
                return False
            if not _verify(passkey, row.passkey_hash):
                failures = row.failed_attempts + 1
                connection.execute(
                    text("""UPDATE admin_credentials SET failed_attempts=LEAST(5,:failures),
                    locked_until=CASE WHEN :failures>=5
                      THEN clock_timestamp()+interval '10 minutes' ELSE locked_until END
                    WHERE username=:username"""),
                    dict(username=self.settings.admin_username, failures=failures),
                )
                return False
            connection.execute(
                text("""UPDATE admin_credentials SET password_hash=:password,
                must_change_password=false,failed_attempts=0,locked_until=NULL,updated_at=now()
                WHERE username=:username"""),
                dict(username=self.settings.admin_username, password=_encode(password)),
            )
            connection.execute(
                text("""DELETE FROM sessions WHERE owner_id=(
                SELECT id FROM users WHERE issuer=:issuer AND subject=:username)"""),
                dict(issuer=ISSUER, username=self.settings.admin_username),
            )
            return True
