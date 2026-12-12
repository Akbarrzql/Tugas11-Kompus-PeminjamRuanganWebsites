"""Pengujian API dengan Flask test client.  Jalankan: pytest -q"""
import sys
from datetime import date, timedelta
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app import create_app  # noqa: E402

TOMORROW = (date.today() + timedelta(days=10)).isoformat()


@pytest.fixture()
def client(tmp_path):
    app = create_app({"DATA_FILE": str(tmp_path / "data.json"), "SECRET_KEY": "test", "TESTING": True})
    return app.test_client()


def login(client, email, password):
    res = client.post("/api/auth/login", json={"email": email, "password": password})
    assert res.status_code == 200, res.get_json()
    return {"Authorization": f"Bearer {res.get_json()['token']}"}


@pytest.fixture()
def admin(client):
    return login(client, "admin@telkomuniversity.ac.id", "admin12345")


@pytest.fixture()
def student(client):
    return login(client, "pangeran@student.telkomuniversity.ac.id", "mahasiswa123")


def test_health(client):
    assert client.get("/api/health").get_json()["status"] == "ok"


def test_register_and_login(client):
    payload = {
        "name": "Mahasiswa Baru", "nim": "1030124099999", "email": "baru@student.telkomuniversity.ac.id",
        "password": "rahasia123", "password_confirm": "rahasia123",
    }
    assert client.post("/api/auth/register", json=payload).status_code == 201
    # email ganda ditolak
    res = client.post("/api/auth/register", json=payload)
    assert res.status_code == 422 and "email" in res.get_json()["errors"]
    headers = login(client, payload["email"], payload["password"])
    me = client.get("/api/auth/me", headers=headers).get_json()["user"]
    assert me["role"] == "mahasiswa" and "password_hash" not in me


def test_register_validation(client):
    res = client.post("/api/auth/register", json={
        "name": "A", "nim": "abc", "email": "salah", "password": "123", "password_confirm": "456",
    })
    errors = res.get_json()["errors"]
    assert res.status_code == 422
    assert {"name", "nim", "email", "password"} <= set(errors)


def test_wrong_password(client):
    res = client.post("/api/auth/login", json={"email": "admin@telkomuniversity.ac.id", "password": "salah"})
    assert res.status_code == 401


def test_requires_auth(client):
    assert client.get("/api/rooms").status_code == 401
    assert client.get("/api/rooms", headers={"Authorization": "Bearer palsu"}).status_code == 401


def test_room_search_and_filter(client, student):
    rooms = client.get("/api/rooms?q=tult", headers=student).get_json()["rooms"]
    assert rooms and all("TULT" in r["name"] or r["building"] == "TULT" for r in rooms)
    rooms = client.get("/api/rooms?building=Gd. Panambulai", headers=student).get_json()["rooms"]
    assert rooms and all(r["building"] == "Gd. Panambulai" for r in rooms)


def test_room_crud_admin_only(client, admin, student):
    body = {"name": "Lab Baru", "capacity": 30, "building": "TULT", "floor": 8}
    assert client.post("/api/rooms", json=body, headers=student).status_code == 403
    res = client.post("/api/rooms", json=body, headers=admin)
    assert res.status_code == 201
    room = res.get_json()["room"]
    assert room["location"] == "TULT Lt. 8"
    res = client.put(f"/api/rooms/{room['id']}", json={**body, "capacity": 35}, headers=admin)
    assert res.get_json()["room"]["capacity"] == 35
    assert client.delete(f"/api/rooms/{room['id']}", headers=admin).status_code == 200


def test_booking_flow_and_conflict(client, admin, student):
    slot = {"room_id": 7, "date": TOMORROW, "start_time": "10:00", "end_time": "12:00"}
    q = "&".join(f"{k}={v}" for k, v in slot.items())
    assert client.get(f"/api/bookings/availability?{q}", headers=student).get_json()["available"] is True

    res = client.post("/api/bookings", json={**slot, "purpose": "Rapat kelompok"}, headers=student)
    assert res.status_code == 201
    booking = res.get_json()["booking"]
    assert booking["status"] == "menunggu"

    # jadwal tumpang tindih -> bentrok
    clash = {**slot, "start_time": "11:00", "end_time": "13:00", "purpose": "Rapat lain"}
    assert client.post("/api/bookings", json=clash, headers=admin).status_code == 409
    avail = client.get(f"/api/bookings/availability?{q}", headers=student).get_json()
    assert avail["available"] is False

    # jadwal bersebelahan -> boleh
    ok = {**slot, "start_time": "12:00", "end_time": "13:00", "purpose": "Rapat lanjutan"}
    assert client.post("/api/bookings", json=ok, headers=admin).status_code == 201

    # mahasiswa tidak bisa menyetujui
    url = f"/api/bookings/{booking['id']}/status"
    assert client.patch(url, json={"status": "disetujui"}, headers=student).status_code == 403
    res = client.patch(url, json={"status": "disetujui"}, headers=admin)
    assert res.get_json()["booking"]["status"] == "disetujui"

    # pemesanan aktif menghalangi penghapusan ruangan
    assert client.delete("/api/rooms/7", headers=admin).status_code == 409

    # batal
    res = client.patch(f"/api/bookings/{booking['id']}/cancel", headers=student)
    assert res.get_json()["booking"]["status"] == "dibatalkan"
    assert client.get(f"/api/bookings/availability?{q}", headers=student).get_json()["available"] is True


def test_booking_validation(client, student):
    past = (date.today() - timedelta(days=1)).isoformat()
    cases = [
        {"room_id": 1, "date": past, "start_time": "10:00", "end_time": "12:00", "purpose": "Rapat"},
        {"room_id": 1, "date": TOMORROW, "start_time": "12:00", "end_time": "10:00", "purpose": "Rapat"},
        {"room_id": 1, "date": TOMORROW, "start_time": "05:00", "end_time": "06:00", "purpose": "Rapat"},
        {"room_id": 999, "date": TOMORROW, "start_time": "10:00", "end_time": "12:00", "purpose": "Rapat"},
        {"room_id": 1, "date": TOMORROW, "start_time": "10:00", "end_time": "12:00", "purpose": ""},
    ]
    for body in cases:
        assert client.post("/api/bookings", json=body, headers=student).status_code == 422, body


def test_student_sees_only_own_bookings(client, student):
    bookings = client.get("/api/bookings", headers=student).get_json()["bookings"]
    assert bookings and all(b["user_id"] == 2 for b in bookings)
    # seed: pemesanan disetujui yang sudah lewat tampil sebagai "selesai"
    selesai = client.get("/api/bookings?status=selesai", headers=student).get_json()["bookings"]
    assert len(selesai) == 1


def test_dashboard(client, admin, student):
    stats = client.get("/api/dashboard", headers=admin).get_json()["stats"]
    assert stats["rooms_total"] == 12 and stats["pending_bookings"] == 3
    assert client.get("/api/dashboard", headers=student).get_json()["scope"] == "mine"


def test_users_admin(client, admin, student):
    assert client.get("/api/users", headers=student).status_code == 403
    users = client.get("/api/users", headers=admin).get_json()["users"]
    assert len(users) == 4
    assert client.patch("/api/users/1/role", json={"role": "mahasiswa"}, headers=admin).status_code == 409
    assert client.patch("/api/users/3/role", json={"role": "admin"}, headers=admin).status_code == 200


def test_change_password_invalidates_old_token(client, student):
    res = client.put("/api/auth/me/password", headers=student, json={
        "current_password": "mahasiswa123", "password": "sandibaru123", "password_confirm": "sandibaru123",
    })
    assert res.status_code == 200
    assert client.get("/api/auth/me", headers=student).status_code == 401
    login(client, "pangeran@student.telkomuniversity.ac.id", "sandibaru123")


def test_cors_preflight(client):
    res = client.options("/api/bookings", headers={"Origin": "http://localhost:5500"})
    assert res.headers["Access-Control-Allow-Origin"] == "*"
    assert "Authorization" in res.headers["Access-Control-Allow-Headers"]


# ---- Twelve-Factor III (Config): konfigurasi dari environment variable ----

@pytest.fixture()
def pulihkan_config(monkeypatch):
    """Muat ulang modul config setelah tes agar nilai asli kembali."""
    import importlib

    import config

    yield
    monkeypatch.undo()
    importlib.reload(config)


def test_config_dibaca_dari_environment(monkeypatch, pulihkan_config):
    import importlib

    import config

    monkeypatch.setenv("TOKEN_TTL", "123")
    monkeypatch.setenv("OPEN_TIME", "08:30")
    importlib.reload(config)
    assert config.Config.TOKEN_TTL == 123
    assert config.Config.OPEN_TIME == "08:30"


def test_production_menolak_secret_bawaan(monkeypatch, pulihkan_config):
    import importlib

    import config

    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.delenv("SECRET_KEY", raising=False)
    importlib.reload(config)
    with pytest.raises(RuntimeError):
        config.validate(config.Config)
    monkeypatch.setenv("SECRET_KEY", "rahasia-acak")
    importlib.reload(config)
    config.validate(config.Config)  # tidak error
