
import hashlib
import secrets


def hash_value(value: str) -> str:
    return hashlib.sha256(value.encode()).hexdigest()


def create_token():
    token = secrets.token_urlsafe(32)
    return token, hash_value(token)


def verify_password(password: str, password_hash: str):
    return hash_value(password) == password_hash
