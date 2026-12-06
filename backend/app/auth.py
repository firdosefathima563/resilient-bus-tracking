"""Simple security: a PIN per bus for drivers, a token for the admin."""
import hashlib
import hmac
import secrets

from fastapi import Header, HTTPException
from sqlalchemy.orm import Session

from .config import settings
from .models import Bus

ITERATIONS = 50_000


def hash_pin(pin: str) -> str:
    """Never store the PIN itself, only a salted hash of it."""
    salt = secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", pin.encode(), salt.encode(), ITERATIONS)
    return f"{salt}${digest.hex()}"


def verify_pin(pin: str, stored: str) -> bool:
    salt, digest = stored.split("$", 1)
    check = hashlib.pbkdf2_hmac("sha256", pin.encode(), salt.encode(), ITERATIONS)
    return hmac.compare_digest(check.hex(), digest)


def authorised_bus(db: Session, bus_id: int, pin: str | None) -> Bus:
    bus = db.get(Bus, bus_id)
    # Same error for "no such bus" and "wrong PIN" so nothing is revealed.
    if bus is None or not pin or not verify_pin(pin, bus.pin_hash):
        raise HTTPException(401, "Invalid bus or driver PIN")
    return bus


def require_admin(x_admin_token: str | None = Header(default=None)):
    if not x_admin_token or not hmac.compare_digest(
            x_admin_token.encode(), settings.admin_token.encode()):
        raise HTTPException(401, "Invalid admin token")
