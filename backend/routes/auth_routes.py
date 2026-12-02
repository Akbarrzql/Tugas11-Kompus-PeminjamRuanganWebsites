"""UC-01 Registrasi, UC-02 Login, serta profil pengguna."""
from flask import Blueprint, current_app, g, jsonify, request
from werkzeug.security import check_password_hash, generate_password_hash

from auth import create_token, login_required
from storage import next_id
from utils import EMAIL_RE, NIM_RE, ApiError, clean_str, now_iso, public_user, require_json

bp = Blueprint("auth", __name__, url_prefix="/api/auth")


def _validate_profile(payload, data, current_user_id=None):
    errors = {}
    name = clean_str(payload.get("name"), 100)
    nim = clean_str(payload.get("nim"), 20)
    email = clean_str(payload.get("email"), 120).lower()

    if len(name) < 3:
        errors["name"] = "Nama lengkap minimal 3 karakter."
    if not NIM_RE.match(nim):
        errors["nim"] = "NIM harus berupa 8-15 digit angka."
    if not EMAIL_RE.match(email):
        errors["email"] = "Format email tidak valid."

    for u in data["users"]:
        if u["id"] == current_user_id:
            continue
        if u["email"] == email:
            errors["email"] = "Email sudah terdaftar."
        if nim and u.get("nim") == nim:
            errors["nim"] = "NIM sudah terdaftar."
    return name, nim, email, errors


def _validate_password(password, confirm, errors, field="password"):
    if len(password) < 8:
        errors[field] = "Kata sandi minimal 8 karakter."
    elif password != confirm:
        errors["password_confirm"] = "Konfirmasi kata sandi tidak sama."


@bp.post("/register")
def register():
    payload = require_json(request)
    password = str(payload.get("password", ""))
    confirm = str(payload.get("password_confirm", ""))

    with current_app.store.transaction() as data:
        name, nim, email, errors = _validate_profile(payload, data)
        _validate_password(password, confirm, errors)
        if errors:
            raise ApiError("Periksa kembali data pendaftaran.", 422, errors)

        user = {
            "id": next_id(data, "users"),
            "name": name,
            "nim": nim,
            "email": email,
            "password_hash": generate_password_hash(password),
            "password_version": 1,
            "role": "mahasiswa",
            "created_at": now_iso(),
        }
        data["users"].append(user)

    return jsonify({"message": "Pendaftaran berhasil, silakan masuk.", "user": public_user(user)}), 201


@bp.post("/login")
def login():
    payload = require_json(request)
    email = clean_str(payload.get("email"), 120).lower()
    password = str(payload.get("password", ""))
    remember = bool(payload.get("remember"))

    if not email or not password:
        raise ApiError("Email dan kata sandi wajib diisi.", 422)

    data = current_app.store.read()
    user = next((u for u in data["users"] if u["email"] == email), None)
    if not user or not check_password_hash(user["password_hash"], password):
        raise ApiError("Email atau kata sandi salah.", 401)

    token, ttl = create_token(user, remember)
    return jsonify({"token": token, "expires_in": ttl, "user": public_user(user)})


@bp.get("/me")
@login_required
def me():
    return jsonify({"user": public_user(g.user)})


@bp.put("/me")
@login_required
def update_me():
    payload = require_json(request)
    with current_app.store.transaction() as data:
        user = next(u for u in data["users"] if u["id"] == g.user["id"])
        name, nim, email, errors = _validate_profile(payload, data, current_user_id=user["id"])
        if errors:
            raise ApiError("Periksa kembali data profil.", 422, errors)
        user.update({"name": name, "nim": nim, "email": email, "updated_at": now_iso()})
    return jsonify({"message": "Profil berhasil diperbarui.", "user": public_user(user)})


@bp.put("/me/password")
@login_required
def change_password():
    payload = require_json(request)
    current_pw = str(payload.get("current_password", ""))
    new_pw = str(payload.get("password", ""))
    confirm = str(payload.get("password_confirm", ""))

    with current_app.store.transaction() as data:
        user = next(u for u in data["users"] if u["id"] == g.user["id"])
        errors = {}
        if not check_password_hash(user["password_hash"], current_pw):
            errors["current_password"] = "Kata sandi lama salah."
        _validate_password(new_pw, confirm, errors)
        if errors:
            raise ApiError("Gagal mengubah kata sandi.", 422, errors)
        user["password_hash"] = generate_password_hash(new_pw)
        # menaikkan versi membuat token lama tidak berlaku lagi
        user["password_version"] = user.get("password_version", 1) + 1
        user["updated_at"] = now_iso()

    token, ttl = create_token(user)
    return jsonify({"message": "Kata sandi berhasil diubah.", "token": token, "expires_in": ttl})
