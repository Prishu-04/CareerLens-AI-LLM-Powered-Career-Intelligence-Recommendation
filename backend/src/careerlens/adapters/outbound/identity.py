from base64 import urlsafe_b64encode
from hashlib import sha256
from urllib.parse import urlencode, urlsplit

import httpx
import jwt

from careerlens.config import Settings
from careerlens.domain.core import InvalidIdentity, LoginFlow


class LocalIdentity:
    issuer = "local:development"

    def __init__(self, settings: Settings):
        if not settings.local_dev_identity_enabled or settings.app_env == "production":
            raise InvalidIdentity

    def authorize(self, flow: LoginFlow) -> str:
        return "/api/v1/auth/callback?" + urlencode(dict(code="fixture", state=flow.state))

    def exchange(self, code: str, flow: LoginFlow) -> str:
        if code != "fixture":
            raise InvalidIdentity
        return "synthetic-student"


class OIDC:
    def __init__(self, settings: Settings, transport: httpx.BaseTransport | None = None):
        self.issuer = settings.oidc_issuer
        self.client_id = settings.oidc_client_id
        self.secret = settings.oidc_client_secret
        self.callback = settings.app_origin + "/api/v1/auth/callback"
        self.transport = transport

    def endpoints(self, client: httpx.Client) -> dict[str, str]:
        data = (
            client.get(self.issuer.rstrip("/") + "/.well-known/openid-configuration")
            .raise_for_status()
            .json()
        )
        if data["issuer"] != self.issuer:
            raise InvalidIdentity
        result = {}
        for field in ("authorization_endpoint", "token_endpoint", "jwks_uri"):
            endpoint = urlsplit(data[field])
            if (
                endpoint.scheme != "https"
                or not endpoint.hostname
                or endpoint.username
                or endpoint.fragment
            ):
                raise InvalidIdentity
            result[field] = data[field]
        return result

    def authorize(self, flow: LoginFlow) -> str:
        with httpx.Client(transport=self.transport, timeout=5) as client:
            url = self.endpoints(client)["authorization_endpoint"]
        challenge = urlsafe_b64encode(sha256(flow.verifier.encode()).digest()).decode().rstrip("=")
        return (
            url
            + ("&" if "?" in url else "?")
            + urlencode(
                dict(
                    scope="openid",
                    response_type="code",
                    client_id=self.client_id,
                    redirect_uri=self.callback,
                    state=flow.state,
                    nonce=flow.nonce,
                    code_challenge=challenge,
                    code_challenge_method="S256",
                )
            )
        )

    def exchange(self, code: str, flow: LoginFlow) -> str:
        with httpx.Client(transport=self.transport, timeout=5) as client:
            endpoints = self.endpoints(client)
            secret = self.secret.get_secret_value()
            auth = httpx.BasicAuth(self.client_id, secret) if secret else httpx.USE_CLIENT_DEFAULT
            token = (
                client.post(
                    endpoints["token_endpoint"],
                    auth=auth,
                    data=dict(
                        grant_type="authorization_code",
                        client_id=self.client_id,
                        code=code,
                        redirect_uri=self.callback,
                        code_verifier=flow.verifier,
                    ),
                )
                .raise_for_status()
                .json()["id_token"]
            )
            keys = client.get(endpoints["jwks_uri"]).raise_for_status().json()
        header = jwt.get_unverified_header(token)
        kid, algorithm = header["kid"], header["alg"]
        # Pin each accepted algorithm to its key type. Symmetric algorithms stay rejected.
        kty = {"RS256": "RSA", "ES256": "EC"}[algorithm]
        (key,) = [
            k
            for k in keys["keys"]
            if k.get("kid") == kid
            and k["kty"] == kty
            and k.get("use", "sig") == "sig"
            and k.get("alg", algorithm) == algorithm
        ]
        claims = jwt.decode(
            token,
            jwt.PyJWK.from_dict(key).key,
            algorithms=[algorithm],
            audience=self.client_id,
            issuer=self.issuer,
            options={"strict_aud": True, "require": ["exp", "iat", "sub", "nonce", "iss", "aud"]},
        )
        if (
            claims["nonce"] != flow.nonce
            or claims.get("azp", self.client_id) != self.client_id
            or not isinstance(claims["sub"], str)
            or not claims["sub"]
        ):
            raise InvalidIdentity
        return str(claims["sub"])
