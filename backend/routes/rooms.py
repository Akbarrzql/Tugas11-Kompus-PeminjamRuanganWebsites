"""UC-03 Lihat ruangan dan UC-07 Kelola ruangan (admin)."""
from flask import Blueprint, current_app, jsonify, request

from auth import admin_required, login_required
from storage import next_id
from utils import ACTIVE_STATUSES, ApiError, booking_end, clean_str, now, now_iso, public_room, require_json

bp = Blueprint("rooms", __name__, url_prefix="/api/rooms")


def _get_room(data, room_id):
    room = next((r for r in data["rooms"] if r["id"] == room_id), None)
    if not room:
        raise ApiError("Ruangan tidak ditemukan.", 404)
    return room


def _validate_room(payload, data, room_id=None):
    errors = {}
    name = clean_str(payload.get("name"), 80)
    building = clean_str(payload.get("building"), 80)
    facilities = clean_str(payload.get("facilities"), 300)
    floor_raw = payload.get("floor")
    capacity_raw = payload.get("capacity")

    if len(name) < 2:
        errors["name"] = "Nama ruangan wajib diisi."
    elif any(r["name"].lower() == name.lower() and r["id"] != room_id for r in data["rooms"]):
        errors["name"] = "Nama ruangan sudah dipakai."
    if not building:
        errors["building"] = "Gedung wajib diisi."

    try:
        capacity = int(capacity_raw)
        if capacity < 1 or capacity > 2000:
            raise ValueError
    except (TypeError, ValueError):
        errors["capacity"] = "Kapasitas harus angka 1-2000."
        capacity = None

    floor = None
    if floor_raw not in (None, ""):
        try:
            floor = int(floor_raw)
            if floor < 0 or floor > 50:
                raise ValueError
        except (TypeError, ValueError):
            errors["floor"] = "Lantai harus angka 0-50."

    if errors:
        raise ApiError("Periksa kembali data ruangan.", 422, errors)
    return {"name": name, "building": building, "floor": floor, "capacity": capacity, "facilities": facilities}


@bp.get("")
@login_required
def list_rooms():
    q = clean_str(request.args.get("q"), 80).lower()
    building = clean_str(request.args.get("building"), 80)
    data = current_app.store.read()

    rooms = data["rooms"]
    if q:
        rooms = [r for r in rooms if q in r["name"].lower() or q in r["building"].lower()]
    if building:
        rooms = [r for r in rooms if r["building"] == building]
    rooms = sorted(rooms, key=lambda r: r["name"].lower())
    return jsonify({"rooms": [public_room(r) for r in rooms], "total": len(rooms)})


@bp.get("/buildings")
@login_required
def list_buildings():
    data = current_app.store.read()
    return jsonify({"buildings": sorted({r["building"] for r in data["rooms"]})})


@bp.get("/<int:room_id>")
@login_required
def get_room(room_id):
    data = current_app.store.read()
    room = _get_room(data, room_id)
    current = now()
    # jadwal terisi yang akan datang (tanpa data pribadi peminjam)
    schedule = sorted(
        (
            {"date": b["date"], "start_time": b["start_time"], "end_time": b["end_time"], "status": b["status"]}
            for b in data["bookings"]
            if b["room_id"] == room_id and b["status"] in ACTIVE_STATUSES and booking_end(b) > current
        ),
        key=lambda s: (s["date"], s["start_time"]),
    )[:10]
    return jsonify({"room": public_room(room), "schedule": schedule})


@bp.post("")
@admin_required
def create_room():
    payload = require_json(request)
    with current_app.store.transaction() as data:
        fields = _validate_room(payload, data)
        room = {"id": next_id(data, "rooms"), **fields, "created_at": now_iso(), "updated_at": now_iso()}
        data["rooms"].append(room)
    return jsonify({"message": "Ruangan berhasil ditambahkan.", "room": public_room(room)}), 201


@bp.put("/<int:room_id>")
@admin_required
def update_room(room_id):
    payload = require_json(request)
    with current_app.store.transaction() as data:
        room = _get_room(data, room_id)
        fields = _validate_room(payload, data, room_id=room_id)
        room.update(fields, updated_at=now_iso())
    return jsonify({"message": "Ruangan berhasil diperbarui.", "room": public_room(room)})


@bp.delete("/<int:room_id>")
@admin_required
def delete_room(room_id):
    with current_app.store.transaction() as data:
        room = _get_room(data, room_id)
        current = now()
        upcoming = [
            b for b in data["bookings"]
            if b["room_id"] == room_id and b["status"] in ACTIVE_STATUSES and booking_end(b) > current
        ]
        if upcoming:
            raise ApiError(
                f"Ruangan masih memiliki {len(upcoming)} pemesanan aktif. Batalkan/tolak dulu sebelum menghapus.", 409
            )
        # simpan nama ruangan pada riwayat pemesanan agar riwayat tetap terbaca
        for b in data["bookings"]:
            if b["room_id"] == room_id:
                b["room_name"] = room["name"]
        data["rooms"].remove(room)
    return jsonify({"message": "Ruangan berhasil dihapus."})
