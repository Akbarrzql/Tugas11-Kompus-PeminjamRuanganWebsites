"""Autentikasi berbasis token (Bearer) yang ditandatangani.

Token bersifat stateless (tidak disimpan di server), sehingga cocok untuk
banyak instance back-end di belakang Load Balancer: instance mana pun yang
memiliki SECRET_KEY yang sama dapat memverifikasi token.
"""
from datetime import datetime, timezone
from functools import wraps

from flask import current_app, g, request
from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer

from utils import ApiError

TOKEN_SALT = "pesan-ruangan-auth"


def _serializer():
    return URLSafeTimedSerializer(current_app.config["SECRET_KEY"], salt=TOKEN_SALT)


def create_token(user, remember=False):
    ttl = current_app.config["TOKEN_TTL_REMEMBER" if remember else "TOKEN_TTL"]
    token = _serializer().dumps({"uid": user["id"], "ttl": ttl, "pv": user.get("password_version", 1)})
    return token, ttl


def _load_token(token):
    try:
        # max_age besar dulu, lalu cek ttl yang tertanam di token
        payload, issued = _serializer().loads(token, max_age=current_app.config["TOKEN_TTL_REMEMBER"], return_timestamp=True)
    except SignatureExpired:
        raise ApiError("Sesi telah berakhir, silakan masuk kembali.", 401)
    except BadSignature:
        raise ApiError("Token tidak valid, silakan masuk kembali.", 401)
    age = (datetime.now(timezone.utc) - issued).total_seconds()
    if age > payload.get("ttl", 0):
        raise ApiError("Sesi telah berakhir, silakan masuk kembali.", 401)
    return payload


def login_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        header = request.headers.get("Authorization", "")
        if not header.startswith("Bearer "):
            raise ApiError("Silakan masuk terlebih dahulu.", 401)
        payload = _load_token(header[7:].strip())
        data = current_app.store.read()
        user = next((u for u in data["users"] if u["id"] == payload["uid"]), None)
        if not user or user.get("password_version", 1) != payload.get("pv", 1):
            raise ApiError("Sesi tidak valid, silakan masuk kembali.", 401)
        g.user = user
        return fn(*args, **kwargs)

    return wrapper


def admin_required(fn):
    @wraps(fn)
    @login_required
    def wrapper(*args, **kwargs):
        if g.user["role"] != "admin":
            raise ApiError("Hanya admin yang dapat melakukan aksi ini.", 403)
        return fn(*args, **kwargs)

    return wrapper
