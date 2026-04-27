import hashlib
import os
from datetime import datetime, timedelta
from jose import jwt
from app.config import settings

def verify_password(plain_password, hashed_password):
    salt, hash_val = hashed_password.split(':')
    return hashlib.sha256(salt.encode() + plain_password.encode()).hexdigest() == hash_val

def get_password_hash(password):
    salt = os.urandom(16).hex()
    hash_val = hashlib.sha256(salt.encode() + password.encode()).hexdigest()
    return f"{salt}:{hash_val}"

def create_access_token(data: dict, expires_delta: timedelta = None):
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)
    return encoded_jwt
