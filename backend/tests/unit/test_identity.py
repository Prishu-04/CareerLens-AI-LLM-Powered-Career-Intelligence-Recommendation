import time

import httpx
import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import ec, rsa

from careerlens.adapters.outbound.identity import OIDC
from careerlens.config import Settings
from careerlens.domain.core import LoginFlow

ISSUER = "https://issuer.example"


@pytest.mark.parametrize("algorithm", ["RS256", "ES256"])
def test_oidc_accepts_asymmetric_id_tokens(algorithm: str) -> None:
    if algorithm == "RS256":
        key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
        jwk = jwt.algorithms.RSAAlgorithm.to_jwk(key.public_key(), as_dict=True)
    else:
        key = ec.generate_private_key(ec.SECP256R1())
        jwk = jwt.algorithms.ECAlgorithm.to_jwk(key.public_key(), as_dict=True)
    now = int(time.time())
    claims = dict(iss=ISSUER, aud="client", sub="student", iat=now, exp=now + 60, nonce="nonce")
    token = jwt.encode(claims, key, algorithm=algorithm, headers={"kid": "k"})

    def respond(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/keys":
            return httpx.Response(200, json={"keys": [dict(jwk, kid="k")]})
        if request.url.path == "/token":
            return httpx.Response(200, json={"id_token": token})
        return httpx.Response(
            200,
            json=dict(
                issuer=ISSUER,
                authorization_endpoint=ISSUER + "/authorize",
                token_endpoint=ISSUER + "/token",
                jwks_uri=ISSUER + "/keys",
            ),
        )

    settings = Settings(oidc_issuer=ISSUER, oidc_client_id="client")
    identity = OIDC(settings, httpx.MockTransport(respond))
    assert identity.exchange("code", LoginFlow("state", "nonce", "verifier")) == "student"
