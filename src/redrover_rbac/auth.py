"""JWT verification."""

from __future__ import annotations

from dataclasses import dataclass

from redrover_rbac.config import Settings


class AuthError(Exception):
    def __init__(self, status: int, message: str) -> None:
        super().__init__(message)
        self.status = status
        self.message = message


@dataclass
class Caller:
    subject: str
    token: str = ""


def authenticate(settings: Settings, authorization: str | None) -> Caller:
    if not settings.require_auth:
        return Caller(subject="local")
    if not authorization or not authorization.lower().startswith("bearer "):
        raise AuthError(401, "missing bearer token")
    token = authorization.split(" ", 1)[1].strip()
    claims = _decode(settings, token)
    if settings.issuer_url and str(claims.get("iss") or "").rstrip("/") != settings.issuer_url.rstrip("/"):
        raise AuthError(401, "issuer mismatch")
    return Caller(subject=str(claims.get("sub") or "unknown"), token=token)


def _decode(settings: Settings, token: str) -> dict:
    import jwt
    from jwt import PyJWKClient

    if not settings.issuer_url:
        raise AuthError(401, "issuer is required")
    jwks_url = settings.jwks_url or (settings.issuer_url.rstrip("/") + "/protocol/openid-connect/certs")
    jwks = PyJWKClient(jwks_url)
    key = jwks.get_signing_key_from_jwt(token)
    return jwt.decode(
        token,
        key.key,
        algorithms=["RS256"],
        audience=settings.audience,
        issuer=settings.issuer_url.rstrip("/"),
        options={"verify_aud": bool(settings.audience)},
    )
