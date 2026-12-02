"""Data awal (seed) untuk demo aplikasi Pesan Ruangan.

Jalankan ulang untuk mengosongkan & mengisi ulang data:
    python seed.py --reset

Akun demo (KHUSUS PENGUJIAN, ganti/hapus di produksi):
    Admin      : admin@telkomuniversity.ac.id      / admin12345
    Mahasiswa  : pangeran@student.telkomuniversity.ac.id / mahasiswa123
    Mahasiswa  : raditya@student.telkomuniversity.ac.id  / mahasiswa123
    Mahasiswa  : akbar@student.telkomuniversity.ac.id    / mahasiswa123
"""
import sys
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from werkzeug.security import generate_password_hash

from config import Config
from storage import JsonStore

USERS = [
    ("Admin Ruangan", "0000000001", "admin@telkomuniversity.ac.id", "admin12345", "admin"),
    ("Pangeran Clevario Decaesario", "1030124000001", "pangeran@student.telkomuniversity.ac.id", "mahasiswa123", "mahasiswa"),
    ("Raditya Kemal Thooriq", "1030124000002", "raditya@student.telkomuniversity.ac.id", "mahasiswa123", "mahasiswa"),
    ("Akbar Rizqullah Putra Susanto", "1030124000003", "akbar@student.telkomuniversity.ac.id", "mahasiswa123", "mahasiswa"),
]

ROOMS = [
    ("Lab TULT 0601", 40, "TULT", 6, "Proyektor, 40 PC, AC"),
    ("Ruang Rapat A", 12, "Gd. Panambulai", None, "Meja rapat, TV, AC"),
    ("Lab TULT 0608", 40, "TULT", 6, "Proyektor, 40 PC, AC"),
    ("Auditorium TULT", 200, "TULT", 1, "Panggung, sound system, proyektor"),
    ("Lab TULT 0602", 40, "TULT", 6, "Proyektor, 40 PC, AC"),
    ("Lab TULT 0701", 36, "TULT", 7, "Proyektor, 36 PC, AC"),
    ("Ruang Kelas TULT 0503", 50, "TULT", 5, "Proyektor, papan tulis, AC"),
    ("Ruang Kelas TULT 0504", 50, "TULT", 5, "Proyektor, papan tulis, AC"),
    ("Ruang Rapat B", 10, "Gd. Panambulai", None, "Meja rapat, AC"),
    ("Ruang Seminar Panambulai", 80, "Gd. Panambulai", 2, "Proyektor, sound system, AC"),
    ("Ruang Diskusi Open Library 1", 8, "Open Library", 3, "Meja diskusi, TV"),
    ("Ruang Diskusi Open Library 2", 8, "Open Library", 3, "Meja diskusi, TV"),
]

# (room_id, user_id, selisih hari dari hari ini, mulai, selesai, keperluan, status)
BOOKINGS = [
    (4, 2, -4, "09:00", "11:00", "Seminar himpunan mahasiswa", "disetujui"),
    (3, 4, -2, "15:00", "17:00", "Praktikum tambahan Komputasi Awan", "ditolak"),
    (2, 3, 2, "13:00", "15:00", "Rapat kelompok Tugas Besar", "disetujui"),
    (6, 3, 1, "14:00", "16:00", "Belajar bersama persiapan UAS", "menunggu"),
    (5, 4, 3, "08:00", "10:00", "Asistensi praktikum", "menunggu"),
    (1, 2, 1, "10:00", "12:00", "Rapat kelompok Tugas Besar", "menunggu"),
]


def build_seed_data(tz_name=Config.TIMEZONE):
    now = datetime.now(ZoneInfo(tz_name)).replace(tzinfo=None, microsecond=0)
    today = now.date()
    stamp = now.isoformat()

    users = [
        {
            "id": i,
            "name": name,
            "nim": nim,
            "email": email,
            "password_hash": generate_password_hash(pw),
            "password_version": 1,
            "role": role,
            "created_at": stamp,
        }
        for i, (name, nim, email, pw, role) in enumerate(USERS, start=1)
    ]
    rooms = [
        {
            "id": i,
            "name": name,
            "capacity": cap,
            "building": building,
            "floor": floor,
            "facilities": fac,
            "created_at": stamp,
            "updated_at": stamp,
        }
        for i, (name, cap, building, floor, fac) in enumerate(ROOMS, start=1)
    ]
    bookings = []
    for i, (room_id, user_id, offset, start, end, purpose, status) in enumerate(BOOKINGS, start=1):
        created = (now - timedelta(hours=len(BOOKINGS) - i)).isoformat()
        bookings.append({
            "id": i,
            "room_id": room_id,
            "user_id": user_id,
            "date": (today + timedelta(days=offset)).isoformat(),
            "start_time": start,
            "end_time": end,
            "purpose": purpose,
            "status": status,
            "note": "Bentrok dengan jadwal praktikum resmi." if status == "ditolak" else "",
            "created_at": created,
            "updated_at": created,
        })

    return {
        "meta": {"next_id": {"users": len(users) + 1, "rooms": len(rooms) + 1, "bookings": len(bookings) + 1}},
        "users": users,
        "rooms": rooms,
        "bookings": bookings,
    }


def seed(store, force=False, tz_name=Config.TIMEZONE):
    if store.exists() and not force:
        return False
    store.replace_all(build_seed_data(tz_name))
    return True


if __name__ == "__main__":
    store = JsonStore(Config.DATA_FILE)
    done = seed(store, force="--reset" in sys.argv)
    print(f"Data awal ditulis ke {Config.DATA_FILE}" if done else "data.json sudah ada (pakai --reset untuk menimpa).")
