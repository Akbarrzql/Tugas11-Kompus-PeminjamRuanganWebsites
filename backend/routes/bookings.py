"""UC-04 Cek ketersediaan, UC-05 Pesan ruangan, UC-06 Riwayat & batal, UC-08 Persetujuan (admin)."""
from datetime import datetime

from flask import Blueprint, current_app, g, jsonify, request

from auth import admin_required, login_required
from storage import next_id
from utils import (
    ApiError,
    booking_end,
    clean_str,
    effective_status,
    find_conflicts,
    now,
    now_iso,
    parse_date,
    parse_time,
    public_booking,
    require_json,
)

bp = Blueprint("bookings", __name__, url_prefix="/api/bookings")

STATUS_FILTERS = {"menunggu", "disetujui", "ditolak", "selesai", "dibatalkan"}


def _validate_slot(data, room_id_raw, date_raw, start_raw, end_raw):
    """Validasi ruangan, tanggal, dan jam. Mengembalikan (room, date_str, start, end)."""
    errors = {}
    try:
        room_id = int(room_id_raw)
    except (TypeError, ValueError):
        room_id = None
    room = next((r for r in data["rooms"] if r["id"] == room_id), None)
    if not room:
        errors["room_id"] = "Pilih ruangan yang valid."

    booking_date = parse_date(date_raw)
    start = parse_time(start_raw)
    end = parse_time(end_raw)
    open_t = parse_time(current_app.config["OPEN_TIME"])
    close_t = parse_time(current_app.config["CLOSE_TIME"])

    if not booking_date:
        errors["date"] = "Tanggal wajib diisi."
    if not start:
        errors["start_time"] = "Jam mulai wajib diisi (format HH:MM)."
    if not end:
        errors["end_time"] = "Jam selesai wajib diisi (format HH:MM)."

    if booking_date and start and end:
        if start >= end:
            errors["end_time"] = "Jam selesai harus setelah jam mulai."
        elif start < open_t or end > close_t:
            errors["start_time"] = (
                f"Ruangan hanya dapat dipesan pukul {current_app.config['OPEN_TIME']}-{current_app.config['CLOSE_TIME']}."
            )
        elif datetime.combine(booking_date, start) <= now():
            errors["date"] = "Tanggal dan jam mulai tidak boleh di masa lalu."

    if errors:
        first = next(iter(errors.values()))
        raise ApiError(first, 422, errors)
    return room, booking_date.isoformat(), start.strftime("%H:%M"), end.strftime("%H:%M")


def _get_booking(data, booking_id):
    booking = next((b for b in data["bookings"] if b["id"] == booking_id), None)
    if not booking:
        raise ApiError("Pemesanan tidak ditemukan.", 404)
    return booking


@bp.get("")
@login_required
def list_bookings():
    status = clean_str(request.args.get("status"), 20).lower()
    scope = request.args.get("scope", "all" if g.user["role"] == "admin" else "mine")
    data = current_app.store.read()
    current = now()

    bookings = data["bookings"]
    if g.user["role"] != "admin" or scope == "mine":
        bookings = [b for b in bookings if b["user_id"] == g.user["id"]]

    result = [public_booking(b, data, current) for b in bookings]
    if status in STATUS_FILTERS:
        result = [b for b in result if b["status"] == status]

    result.sort(key=lambda b: (b["date"], b["start_time"]), reverse=True)
    return jsonify({"bookings": result, "total": len(result)})


@bp.get("/availability")
@login_required
def check_availability():
    args = request.args
    exclude = args.get("exclude_id", type=int)
    data = current_app.store.read()
    room, date_str, start, end = _validate_slot(
        data, args.get("room_id"), args.get("date"), args.get("start_time"), args.get("end_time")
    )
    conflicts = find_conflicts(data, room["id"], date_str, start, end, exclude_id=exclude)
    # daftar jadwal yang sudah terisi pada hari itu (membantu pengguna memilih jam lain)
    booked = sorted(
        (
            {"start_time": b["start_time"], "end_time": b["end_time"], "status": b["status"]}
            for b in data["bookings"]
            if b["room_id"] == room["id"] and b["date"] == date_str and b["status"] in ("menunggu", "disetujui")
        ),
        key=lambda s: s["start_time"],
    )
    if conflicts:
        slots = ", ".join(f"{c['start_time']}-{c['end_time']}" for c in conflicts)
        message = f"Jadwal bentrok dengan pemesanan lain ({slots})."
    else:
        message = "Jadwal tersedia, tidak ada bentrok."
    return jsonify({
        "available": not conflicts,
        "message": message,
        "conflicts": [{"start_time": c["start_time"], "end_time": c["end_time"], "status": c["status"]} for c in conflicts],
        "booked": booked,
    })


@bp.get("/<int:booking_id>")
@login_required
def get_booking(booking_id):
    data = current_app.store.read()
    booking = _get_booking(data, booking_id)
    if g.user["role"] != "admin" and booking["user_id"] != g.user["id"]:
        raise ApiError("Pemesanan tidak ditemukan.", 404)
    return jsonify({"booking": public_booking(booking, data)})


@bp.post("")
@login_required
def create_booking():
    payload = require_json(request)
    purpose = clean_str(payload.get("purpose"), 300)

    with current_app.store.transaction() as data:
        room, date_str, start, end = _validate_slot(
            data, payload.get("room_id"), payload.get("date"), payload.get("start_time"), payload.get("end_time")
        )
        if len(purpose) < 5:
            raise ApiError("Keperluan minimal 5 karakter.", 422, {"purpose": "Keperluan minimal 5 karakter."})

        # Pengecekan bentrok dilakukan di dalam transaksi (terkunci) sehingga
        # dua permintaan bersamaan tidak dapat memesan slot yang sama.
        conflicts = find_conflicts(data, room["id"], date_str, start, end)
        if conflicts:
            slots = ", ".join(f"{c['start_time']}-{c['end_time']}" for c in conflicts)
            raise ApiError(f"Jadwal bentrok dengan pemesanan lain ({slots}).", 409)

        booking = {
            "id": next_id(data, "bookings"),
            "room_id": room["id"],
            "user_id": g.user["id"],
            "date": date_str,
            "start_time": start,
            "end_time": end,
            "purpose": purpose,
            "status": "menunggu",
            "note": "",
            "created_at": now_iso(),
            "updated_at": now_iso(),
        }
        data["bookings"].append(booking)
        result = public_booking(booking, data)

    return jsonify({"message": "Pemesanan berhasil diajukan dan menunggu persetujuan.", "booking": result}), 201


@bp.patch("/<int:booking_id>/cancel")
@login_required
def cancel_booking(booking_id):
    with current_app.store.transaction() as data:
        booking = _get_booking(data, booking_id)
        if g.user["role"] != "admin" and booking["user_id"] != g.user["id"]:
            raise ApiError("Pemesanan tidak ditemukan.", 404)
        status = effective_status(booking)
        if status not in ("menunggu", "disetujui"):
            raise ApiError(f"Pemesanan berstatus '{status}' tidak dapat dibatalkan.", 409)
        booking["status"] = "dibatalkan"
        booking["updated_at"] = now_iso()
        result = public_booking(booking, data)
    return jsonify({"message": "Pemesanan berhasil dibatalkan.", "booking": result})


@bp.patch("/<int:booking_id>/status")
@admin_required
def set_status(booking_id):
    payload = require_json(request)
    new_status = clean_str(payload.get("status"), 20).lower()
    note = clean_str(payload.get("note"), 300)
    if new_status not in ("disetujui", "ditolak"):
        raise ApiError("Status harus 'disetujui' atau 'ditolak'.", 422)

    with current_app.store.transaction() as data:
        booking = _get_booking(data, booking_id)
        if booking["status"] != "menunggu":
            raise ApiError("Hanya pemesanan berstatus menunggu yang dapat diproses.", 409)
        if new_status == "disetujui":
            if booking_end(booking) <= now():
                raise ApiError("Waktu pemesanan sudah lewat, tidak dapat disetujui.", 409)
            clash = find_conflicts(
                data, booking["room_id"], booking["date"], booking["start_time"], booking["end_time"],
                exclude_id=booking["id"], statuses=("disetujui",),
            )
            if clash:
                raise ApiError("Sudah ada pemesanan lain yang disetujui pada jam tersebut.", 409)
        booking["status"] = new_status
        booking["note"] = note
        booking["updated_at"] = now_iso()
        result = public_booking(booking, data)

    label = "disetujui" if new_status == "disetujui" else "ditolak"
    return jsonify({"message": f"Pemesanan berhasil {label}.", "booking": result})
