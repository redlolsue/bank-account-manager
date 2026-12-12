"""pin hashing stuff, the real pin never gets saved only salt$hash"""

import hashlib
import hmac
import secrets

HASH_ITERATIONS: int = 100_000
SALT_BYTES: int = 16


def _derive_hash(pin: str, salt_hex: str) -> str:
    """hashes the pin with the salt"""
    digest = hashlib.pbkdf2_hmac("sha256", pin.encode("utf-8"), bytes.fromhex(salt_hex), HASH_ITERATIONS)
    return digest.hex()


def hash_pin(pin: str) -> str:
    """makes a new salt$hash for a pin"""
    salt_hex = secrets.token_hex(SALT_BYTES)
    return f"{salt_hex}${_derive_hash(pin, salt_hex)}"


def verify_pin(pin: str, stored_hash: str) -> bool:
    """true if pin matches the saved hash, false if wrong or the hash is messed up"""
    try:
        salt_hex, expected_hash = stored_hash.split("$")
        return hmac.compare_digest(_derive_hash(pin, salt_hex), expected_hash)
    except ValueError:
        # hash wasnt in salt$hash format or salt wasnt hex
        return False
