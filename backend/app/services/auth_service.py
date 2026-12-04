import hashlib
import hmac
import secrets
from datetime import datetime, timedelta, timezone
from app.config import get_settings

SESSION_HOURS = 8

def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    derived = hashlib.scrypt(password.encode('utf-8'), salt=salt, n=2**14, r=8, p=1, dklen=32)
    return f'scrypt$16384$8$1${salt.hex()}${derived.hex()}'

def verify_password(password: str, encoded: str) -> bool:
    try:
        algorithm, n, r, p, salt_hex, hash_hex = encoded.split('$')
        if algorithm != 'scrypt':
            return False
        candidate = hashlib.scrypt(password.encode('utf-8'), salt=bytes.fromhex(salt_hex), n=int(n), r=int(r), p=int(p), dklen=len(bytes.fromhex(hash_hex)))
        return hmac.compare_digest(candidate.hex(), hash_hex)
    except (ValueError, TypeError):
        return False

def new_session_credentials() -> tuple[str, str, str, datetime]:
    raw_token = secrets.token_urlsafe(32)
    csrf_token = secrets.token_urlsafe(32)
    token_hash = hashlib.sha256(raw_token.encode()).hexdigest()
    csrf_hash = hashlib.sha256(csrf_token.encode()).hexdigest()
    expiry = datetime.now(timezone.utc) + timedelta(hours=SESSION_HOURS)
    return raw_token, csrf_token, token_hash, expiry

def hash_token(value: str) -> str:
    return hashlib.sha256(value.encode()).hexdigest()

def domain_cookie_settings() -> dict:
    # Preview is HTTPS at the browser edge even though the internal proxy hop is HTTP.
    return {'httponly': True, 'secure': True, 'samesite': 'none', 'path': '/', 'max_age': SESSION_HOURS * 3600}
