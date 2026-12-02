"""Kelola pengguna (khusus admin)."""
from flask import Blueprint, current_app, g, jsonify, request

from auth import admin_required
from utils import ApiError, booking_end, clean_str, now, now_iso, public_user, require_json

bp = Blueprint("users", __name__, url_prefix="/api/users")


def _get_user(data, user_id):
    user = next((u for u in data["users"] if u["id"] == user_id), None)
    if not user:
        raise ApiError("Pengguna tidak ditemukan.", 404)
    return user


@bp.get("")
@admin_required
def list_users():
    q = clean_str(request.args.get("q"), 80).lower()
    role = clean_str(request.args.get("role"), 20)
    data = current_app.store.read()

    users = data["users"]
    if q:
        users = [u for u in users if q in u["name"].lower() or q in u["email"] or q in u.get("nim", "")]
    if role in ("admin", "mahasiswa"):
        users = [u for u in users if u["role"] == role]

    result = []
    for u in sorted(users, key=lambda x: x["name"].lower()):
        item = public_user(u)
        item["total_bookings"] = sum(1 for b in data["bookings"] if b["user_id"] == u["id"])
        result.append(item)
    return jsonify({"users": result, "total": len(result)})


@bp.patch("/<int:user_id>/role")
@admin_required
def set_role(user_id):
    payload = require_json(request)
    role = clean_str(payload.get("role"), 20)
    if role not in ("admin", "mahasiswa"):
        raise ApiError("Peran harus 'admin' atau 'mahasiswa'.", 422)
    if user_id == g.user["id"]:
        raise ApiError("Anda tidak dapat mengubah peran akun sendiri.", 409)
    with current_app.store.transaction() as data:
        user = _get_user(data, user_id)
        user["role"] = role
        user["updated_at"] = now_iso()
    return jsonify({"message": f"Peran {user['name']} diubah menjadi {role}.", "user": public_user(user)})


@bp.delete("/<int:user_id>")
@admin_required
def delete_user(user_id):
    if user_id == g.user["id"]:
        raise ApiError("Anda tidak dapat menghapus akun sendiri.", 409)
    with current_app.store.transaction() as data:
        user = _get_user(data, user_id)
        current = now()
        for b in data["bookings"]:
            if b["user_id"] == user_id:
                b["user_name"] = user["name"]  # riwayat tetap terbaca
                if b["status"] in ("menunggu", "disetujui") and booking_end(b) > current:
                    b["status"] = "dibatalkan"
                    b["note"] = "Dibatalkan otomatis karena akun dihapus."
                    b["updated_at"] = now_iso()
        data["users"].remove(user)
    return jsonify({"message": f"Pengguna {user['name']} berhasil dihapus."})
