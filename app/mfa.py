"""RFC 6238 TOTP, encrypted enrolment, and single-use recovery codes."""
import base64
import hashlib
import hmac
import io
import json
import re
import secrets
import struct
import time
from urllib.parse import quote, urlencode

from cryptography.fernet import Fernet, InvalidToken
import qrcode
from qrcode.image.svg import SvgPathImage

from .config import settings

PERIOD = 30
DIGITS = 6


def _key(purpose):
    return hmac.new(settings.app_secret.encode(), ("share-manager/mfa/" + purpose).encode(), hashlib.sha256).digest()


def _cipher(purpose):
    return Fernet(base64.urlsafe_b64encode(_key(purpose)))


def strong_secret_configured():
    secret = settings.app_secret.strip()
    return len(secret) >= 32 and secret not in {"dev-only-change-me", "replace-with-another-long-random-string"}


def generate_secret():
    return base64.b32encode(secrets.token_bytes(20)).decode().rstrip("=")


def code_at(secret, counter):
    raw = base64.b32decode(secret + "=" * (-len(secret) % 8), casefold=True)
    digest = hmac.new(raw, struct.pack(">Q", counter), hashlib.sha1).digest()
    offset = digest[-1] & 15
    number = struct.unpack(">I", digest[offset:offset + 4])[0] & 0x7fffffff
    return str(number % (10 ** DIGITS)).zfill(DIGITS)


def matching_counter(secret, code, last_counter=None, now=None):
    code = (code or "").strip().replace(" ", "")
    if not re.fullmatch(r"[0-9]{6}", code):
        return None
    current = int(time.time() if now is None else now) // PERIOD
    # One neighbouring step permits small clock differences. Used steps cannot be replayed.
    for counter in (current, current - 1, current + 1):
        if counter >= 0 and (last_counter is None or counter > last_counter):
            if hmac.compare_digest(code_at(secret, counter), code):
                return counter
    return None


def encrypt_secret(secret, owner):
    if not strong_secret_configured():
        raise ValueError("Configure a strong persistent APP_SECRET before enabling two-factor authentication")
    return _cipher("secret/v1").encrypt(json.dumps({"owner": owner, "secret": secret}).encode()).decode()


def decrypt_secret(encrypted, owner):
    payload = json.loads(_cipher("secret/v1").decrypt(encrypted.encode()))
    if payload.get("owner") != owner:
        raise ValueError("Invalid factor owner")
    return payload["secret"]


def seal_setup(secret, owner, session_binding):
    if not session_binding:
        raise ValueError("A valid session is required")
    payload = {"secret": secret, "owner": owner, "session": session_binding}
    return _cipher("setup/v1").encrypt(json.dumps(payload).encode()).decode()


def open_setup(token, owner, session_binding):
    try:
        payload = json.loads(_cipher("setup/v1").decrypt(token.encode(), ttl=600))
        if (payload["owner"] != owner or not session_binding
                or not hmac.compare_digest(payload["session"], session_binding)):
            raise ValueError()
        return payload["secret"]
    except (InvalidToken, ValueError, KeyError, TypeError):
        raise ValueError("Setup expired or invalid. Open Security again to start a new setup.") from None


def qr_data_uri(secret, account):
    issuer = "Share Manager"
    label = quote(f"{issuer}:{account}", safe="")
    uri = f"otpauth://totp/{label}?" + urlencode({"secret": secret, "issuer": issuer, "algorithm": "SHA1", "digits": DIGITS, "period": PERIOD})
    image = qrcode.make(uri, image_factory=SvgPathImage, border=4)
    buffer = io.BytesIO()
    image.save(buffer)
    return "data:image/svg+xml;base64," + base64.b64encode(buffer.getvalue()).decode()


def _recovery_digest(code, owner):
    normalized = code.strip().replace("-", "").replace(" ", "").lower()
    if not re.fullmatch(r"[0-9a-f]{20}", normalized):
        return None
    return hmac.new(_key("recovery/v1"), (owner + ":" + normalized).encode(), hashlib.sha256).hexdigest()


def recovery_hashes(record):
    try:
        values = json.loads(record.totp_recovery_hashes or "[]")
        return values if isinstance(values, list) and all(isinstance(v, str) for v in values) else []
    except (ValueError, TypeError):
        return []


def replace_recovery_codes(record, owner):
    codes = []
    for _ in range(8):
        raw = secrets.token_hex(10)
        codes.append("-".join(raw[i:i + 5] for i in range(0, len(raw), 5)))
    record.totp_recovery_hashes = json.dumps([_recovery_digest(code, owner) for code in codes])
    return codes


def consume_factor(record, code, owner, now=None):
    """Caller must hold a database row lock and commit atomically on success."""
    if not record.totp_secret or not code or len(code) > 64:
        return False
    try:
        secret = decrypt_secret(record.totp_secret, owner)
        counter = matching_counter(secret, code, record.totp_last_counter, now)
    except (InvalidToken, ValueError, TypeError, KeyError):
        return False
    if counter is not None:
        record.totp_last_counter = counter
        return True
    candidate = _recovery_digest(code, owner)
    if candidate is None:
        return False
    values = recovery_hashes(record)
    matched = next((stored for stored in values if hmac.compare_digest(stored, candidate)), None)
    if matched is None:
        return False
    record.totp_recovery_hashes = json.dumps([stored for stored in values if stored != matched])
    return True


def clear_factor(record):
    record.totp_secret = None
    record.totp_last_counter = None
    record.totp_recovery_hashes = None
