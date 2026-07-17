"""Password hashing — stdlib only, no native build step.

pbkdf2_sha256 is not argon2, and a production deployment should swap in argon2id
(via `passlib` or `argon2-cffi`). But it is a real, salted, iterated KDF with a
constant-time compare — not the "md5 the password" placeholder these MVPs usually
ship. The stored format carries its own parameters, so raising the work factor or
switching algorithm later does not invalidate existing hashes.
"""
import hashlib
import hmac
import os

_ALGO = "pbkdf2_sha256"
_ITERATIONS = 200_000


def hash_password(password: str, *, iterations: int = _ITERATIONS) -> str:
    salt = os.urandom(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, iterations)
    return f"{_ALGO}${iterations}${salt.hex()}${dk.hex()}"


def verify_password(password: str, stored: str) -> bool:
    try:
        algo, iters, salt_hex, hash_hex = stored.split("$")
        if algo != _ALGO:
            return False
        dk = hashlib.pbkdf2_hmac(
            "sha256", password.encode(), bytes.fromhex(salt_hex), int(iters))
        # Constant-time: never leak how much of the hash matched via timing.
        return hmac.compare_digest(dk.hex(), hash_hex)
    except (ValueError, AttributeError):
        return False
