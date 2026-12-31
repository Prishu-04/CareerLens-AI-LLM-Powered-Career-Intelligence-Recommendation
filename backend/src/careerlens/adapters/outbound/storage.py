from hashlib import sha256
from pathlib import Path
from uuid import UUID, uuid4

from redis import Redis, RedisError


class LocalObjects:
    def __init__(self, root: str):
        self.root = Path(root).resolve()

    def _path(self, owner: UUID, key: UUID) -> Path:
        path = self.root / UUID(str(owner)).hex / UUID(str(key)).hex
        if path.resolve() != path:
            raise PermissionError
        return path

    def put(self, owner: UUID, data: bytes) -> UUID:
        key = uuid4()
        path = self._path(owner, key)
        path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        with path.open("xb") as output:
            try:
                output.write(data)
                output.flush()
            except OSError:
                output.close()
                path.unlink(missing_ok=True)
                raise
        return key

    def read(self, owner: UUID, key: UUID) -> bytes:
        return self._path(owner, key).read_bytes()

    def delete(self, owner: UUID, key: UUID) -> None:
        self._path(owner, key).unlink(missing_ok=True)


class VercelBlobObjects:
    """Private, owner-scoped objects stored in Vercel Blob."""

    def put(self, owner: UUID, data: bytes) -> UUID:
        from vercel.blob.sync import put_blob

        key = uuid4()
        put_blob(
            self._pathname(owner, key),
            data,
            access="private",
            content_type="application/octet-stream",
        )
        return key

    def read(self, owner: UUID, key: UUID) -> bytes:
        from vercel.blob.sync import get_blob

        return get_blob(self._pathname(owner, key), access="private").body

    def delete(self, owner: UUID, key: UUID) -> None:
        from vercel.blob.sync import delete_blob

        delete_blob(self._pathname(owner, key))

    @staticmethod
    def _pathname(owner: UUID, key: UUID) -> str:
        return f"private/{UUID(str(owner)).hex}/{UUID(str(key)).hex}"


class RedisPublicCache:
    def __init__(self, url: str):
        self.client = Redis.from_url(url, socket_timeout=1, socket_connect_timeout=1)

    def _name(self, version: str, key: str) -> str:
        if not version or ":" in version:
            raise ValueError("Expected a public corpus version")
        return "public:" + version + ":" + sha256(key.encode()).hexdigest()

    def get(self, version: str, key: str) -> bytes | None:
        try:
            value = self.client.get(self._name(version, key))
            return value if isinstance(value, bytes) else None
        except RedisError:
            return None

    def put(self, version: str, key: str, value: bytes, ttl: int) -> None:
        if ttl < 1:
            raise ValueError("TTL required")
        try:
            self.client.set(self._name(version, key), value, ex=ttl)
        except RedisError:
            return
