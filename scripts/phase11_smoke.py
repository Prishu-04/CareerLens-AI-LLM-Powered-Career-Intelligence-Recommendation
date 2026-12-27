"""Disposable Compose exercise or read-only HTTPS staging verification."""

import json
import os
import secrets
import subprocess
import sys
from urllib.error import HTTPError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def smoke(base):
    def check(path, status=200, body=None):
        request = Request(base + path, data=body, headers={"Content-Type": "application/json"})
        try:
            response = build_opener(NoRedirect).open(request, timeout=20)
        except HTTPError as error:
            response = error
        with response:
            if response.status != status:
                raise RuntimeError(f"{path} returned {response.status}")
            print(path, status)
            return response.read()

    check("/")
    check("/demo")
    check("/api/health/ready")
    check("/api/v1/me", 401)
    if json.loads(check("/api/v1/demo/dashboard")).get("synthetic") is not True:
        raise RuntimeError("Missing synthetic disclosure")
    result = json.loads(check("/api/v1/demo/recommendations", body=b'{"synthetic":true,"limit":3}'))
    if (
        not result.get("results")
        or result.get("synthetic_guest") is not True
        or result.get("fallback")
    ):
        raise RuntimeError(f"Missing recommendations, fields {list(result)}")
    features = json.loads(check("/api/v1/features"))
    for feature in ("private_essays", "uploads", "synthetic_import", "chat"):
        if features.get(feature) != "disabled":
            raise RuntimeError(f"Unexpected exposure of {feature}")


def local():
    env = dict(os.environ, P11_DB=secrets.token_hex(24), P11_SESSION=secrets.token_hex(40))
    project = "p11-" + secrets.token_hex(5)

    def compose(*args):
        subprocess.run(
            ["docker", "compose", "-p", project, "-f", "compose.production.yaml", *args],
            env=env,
            check=True,
        )

    try:
        if "--no-build" not in sys.argv:
            compose("build", "api", "web")
        compose("up", "-d", "--wait", "postgres", "redis")
        for _ in range(2):  # Verify initial setup and safe replay.
            compose("run", "--rm", "api", "python", "-m", "careerlens.staging")
        compose("up", "--no-build", "-d", "--wait", "--wait-timeout", "150")
        smoke("http://127.0.0.1:13111")
    finally:
        compose("down")


if __name__ == "__main__":
    if len(sys.argv) == 1 or sys.argv[1:] == ["--no-build"]:
        local()
    elif urlsplit(sys.argv[1]).scheme == "https":
        smoke(sys.argv[1].rstrip("/"))
    else:
        raise SystemExit("Expected an HTTPS staging origin")
