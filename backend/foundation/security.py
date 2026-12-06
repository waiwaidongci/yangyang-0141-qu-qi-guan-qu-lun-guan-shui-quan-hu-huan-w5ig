import hashlib
import hmac
import secrets

ITERATIONS = 240_000


def hash_password(password):
    salt = secrets.token_hex(16)
    return f"{salt}${_derive(password, salt)}"


def _derive(password, salt):
    return hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), ITERATIONS).hex()


def verify_password(password, encoded):
    salt, expected = encoded.split("$", 1)
    return hmac.compare_digest(_derive(password, salt), expected)
