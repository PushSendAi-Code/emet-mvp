"""JWT (HS256), implemented on the standard library.

No PyJWT dependency: a JWT is base64url(header).base64url(payload).base64url(hmac).
Doing it by hand keeps the MVP install-free and makes the security surface fully
visible in ~40 lines. If the token format ever needs RS256 / JWKS for an external
IdP, that lives behind the same issue()/verify() pair.
"""
import base64
import hashlib
import hmac
import json
import time

from ..config import ACCESS_TTL_MIN, JWT_SECRET, REFRESH_TTL_MIN


class TokenError(Exception):
    """Invalid, tampered, expired, or wrong-type token."""


def _b64e(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode()


def _b64d(s: str) -> bytes:
    return base64.urlsafe_b64decode(s + "=" * (-len(s) % 4))


def _sign(signing_input: bytes) -> str:
    return _b64e(hmac.new(JWT_SECRET.encode(), signing_input, hashlib.sha256).digest())


def _encode(claims: dict) -> str:
    header = _b64e(json.dumps({"alg": "HS256", "typ": "JWT"},
                              separators=(",", ":")).encode())
    payload = _b64e(json.dumps(claims, separators=(",", ":")).encode())
    signing_input = f"{header}.{payload}".encode()
    return f"{header}.{payload}.{_sign(signing_input)}"


def issue(principal, *, kind: str = "access") -> str:
    """Mint a signed token for a Principal. `kind` is 'access' or 'refresh'."""
    ttl_min = ACCESS_TTL_MIN if kind == "access" else REFRESH_TTL_MIN
    now = int(time.time())
    return _encode({
        "sub": str(principal.user_id),
        "email": principal.email,
        "role": principal.role,
        "org": principal.org_id,
        "dept": principal.dept_id,
        "team": principal.team_id,
        "name": principal.display_name,
        "type": kind,
        "iat": now,
        "exp": now + ttl_min * 60,
    })


def issue_pair(principal) -> dict:
    return {
        "access_token": issue(principal, kind="access"),
        "refresh_token": issue(principal, kind="refresh"),
        "token_type": "Bearer",
        "expires_in": ACCESS_TTL_MIN * 60,
    }


def verify(token: str, *, expect: str = "access") -> dict:
    """Validate signature, expiry, and token type. Returns the claims or raises."""
    try:
        header_b64, payload_b64, sig = token.split(".")
    except (ValueError, AttributeError):
        raise TokenError("malformed token") from None

    expected = _sign(f"{header_b64}.{payload_b64}".encode())
    if not hmac.compare_digest(sig, expected):
        raise TokenError("bad signature")

    claims = json.loads(_b64d(payload_b64))
    if claims.get("type") != expect:
        raise TokenError(f"expected {expect} token, got {claims.get('type')!r}")
    if claims.get("exp", 0) < int(time.time()):
        raise TokenError("token expired")
    return claims
