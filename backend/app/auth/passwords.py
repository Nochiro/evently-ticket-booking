from secrets import token_urlsafe
from threading import BoundedSemaphore

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError
from argon2.profiles import RFC_9106_LOW_MEMORY

hasher = PasswordHasher.from_parameters(RFC_9106_LOW_MEMORY)
# Bound simultaneous 64 MiB hashes independently from DB transactions.
_hash_slots = BoundedSemaphore(2)
_dummy_hash = hasher.hash(token_urlsafe(32))


def hash_password(password: str) -> str:
    with _hash_slots:
        return hasher.hash(password)


def verify_password(password_hash: str | None, password: str) -> bool:
    with _hash_slots:
        try:
            valid = hasher.verify(password_hash or _dummy_hash, password)
            return valid and password_hash is not None
        except VerificationError, InvalidHashError:
            return False
