"""Fungsi bantu: error API, waktu, validasi, dan serialisasi data."""
import re
from datetime import date, datetime, time
from zoneinfo import ZoneInfo

from flask import current_app, jsonify

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
NIM_RE = re.compile(r"^\d{8,15}$")
TIME_RE = re.compile(r"^([01]\d|2[0-3]):[0-5]\d$")

ACTIVE_STATUSES = ("menunggu", "disetujui")  # status yang memblokir jadwal


class ApiError(Exception):
    def __init__(self, message, status=400, errors=None):
        super().__init__(message)
        self.message = message
        self.status = status
        self.errors = errors or {}

    def to_response(self):
        body = {"message": self.message}
        if self.errors:
            body["errors"] = self.errors
        return jsonify(body), self.status


# ---- waktu ---------------------------------------------------------------
def now():
    return datetime.now(ZoneInfo(current_app.config["TIMEZONE"])).replace(tzinfo=None)


def now_iso():
    return now().isoformat(timespec="seconds")


def parse_date(value):
    try:
        return date.fromisoformat(value)
    except (TypeError, ValueError):
        return None


def parse_time(value):
    if not isinstance(value, str) or not TIME_RE.match(value):
        return None
    return time.fromisoformat(value)


def booking_end(booking):
    return datetime.combine(date.fromisoformat(booking["date"]), time.fromisoformat(booking["end_time"]))


def booking_start(booking):
    return datetime.combine(date.fromisoformat(booking["date"]), time.fromisoformat(booking["start_time"]))


def effective_status(booking, current=None):
    """Pemesanan yang disetujui dan waktunya sudah lewat dianggap 'selesai'."""
    current = current or now()
    if booking["status"] == "disetujui" and booking_end(booking) <= current:
        return "selesai"
    return booking["status"]


def times_overlap(start_a, end_a, start_b, end_b):
    return start_a < end_b and start_b < end_a


def find_conflicts(data, room_id, booking_date, start_time, end_time, exclude_id=None, statuses=ACTIVE_STATUSES):
    conflicts = []
    for b in data["bookings"]:
        if b["room_id"] != room_id or b["date"] != booking_date or b["id"] == exclude_id:
            continue
        if b["status"] not in statuses:
            continue
        if times_overlap(start_time, end_time, b["start_time"], b["end_time"]):
            conflicts.append(b)
    return conflicts


# ---- validasi ------------------------------------------------------------
def clean_str(value, max_len=200):
    if value is None:
        return ""
    return str(value).strip()[:max_len]


def require_json(request):
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        raise ApiError("Body permintaan harus berupa JSON.", 400)
    return payload


# ---- serialisasi ---------------------------------------------------------
def public_user(user):
    return {
        "id": user["id"],
        "name": user["name"],
        "nim": user.get("nim", ""),
        "email": user["email"],
        "role": user["role"],
        "created_at": user.get("created_at"),
    }


def room_location(room):
    floor = room.get("floor")
    return f"{room['building']} Lt. {floor}" if floor not in (None, "") else room["building"]


def public_room(room):
    return {
        "id": room["id"],
        "name": room["name"],
        "capacity": room["capacity"],
        "building": room["building"],
        "floor": room.get("floor"),
        "location": room_location(room),
        "facilities": room.get("facilities", ""),
        "created_at": room.get("created_at"),
        "updated_at": room.get("updated_at"),
    }


def public_booking(booking, data, current=None):
    room = next((r for r in data["rooms"] if r["id"] == booking["room_id"]), None)
    user = next((u for u in data["users"] if u["id"] == booking["user_id"]), None)
    return {
        "id": booking["id"],
        "room_id": booking["room_id"],
        "room_name": room["name"] if room else booking.get("room_name", "(ruangan dihapus)"),
        "room_location": room_location(room) if room else "-",
        "user_id": booking["user_id"],
        "user_name": user["name"] if user else booking.get("user_name", "(pengguna dihapus)"),
        "date": booking["date"],
        "start_time": booking["start_time"],
        "end_time": booking["end_time"],
        "purpose": booking.get("purpose", ""),
        "status": effective_status(booking, current),
        "note": booking.get("note", ""),
        "created_at": booking.get("created_at"),
        "updated_at": booking.get("updated_at"),
    }
