"""Data ringkasan untuk halaman Beranda."""
from flask import Blueprint, current_app, g, jsonify

from auth import login_required
from utils import booking_end, booking_start, now, public_booking

bp = Blueprint("dashboard", __name__, url_prefix="/api/dashboard")


@bp.get("")
@login_required
def dashboard():
    data = current_app.store.read()
    current = now()
    is_admin = g.user["role"] == "admin"

    # Ruangan tersedia = ruangan yang saat ini tidak sedang dipakai (tidak ada pemesanan disetujui yang berlangsung)
    in_use = {
        b["room_id"] for b in data["bookings"]
        if b["status"] == "disetujui" and booking_start(b) <= current < booking_end(b)
    }
    rooms_available = sum(1 for r in data["rooms"] if r["id"] not in in_use)

    scoped = data["bookings"] if is_admin else [b for b in data["bookings"] if b["user_id"] == g.user["id"]]
    active = sum(1 for b in scoped if b["status"] == "disetujui" and booking_end(b) > current)
    pending = sum(1 for b in scoped if b["status"] == "menunggu")

    recent = sorted(scoped, key=lambda b: b.get("created_at") or "", reverse=True)[:5]
    return jsonify({
        "stats": {
            "rooms_available": rooms_available,
            "rooms_total": len(data["rooms"]),
            "active_bookings": active,
            "pending_bookings": pending,
        },
        "recent_bookings": [public_booking(b, data, current) for b in recent],
        "scope": "all" if is_admin else "mine",
    })
