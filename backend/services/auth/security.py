"""Password hashing and token signing helpers. Kept separate from service.py
so the crypto primitives are easy to find and easy to swap later."""
import hashlib
import secrets

from itsdangerous import URLSafeTimedSerializer

from backend.config import HCD_SECRET


def make_salt():
    """A fresh random salt for one user, hex-encoded so it stores cleanly in a CSV cell."""
    return secrets.token_hex(16)


def hash_password(password, salt):
    # pbkdf2 with a per-user salt -- never a bare hash of the password, which
    # a rainbow table would crack instantly.
    return hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), 100_000).hex()


def get_serializer():
    """One signer for the whole app, built from HCD_SECRET. Login tokens are
    just this serializer's signed, timestamped output for a user_id."""
    return URLSafeTimedSerializer(HCD_SECRET)
