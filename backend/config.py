"""Konfigurasi aplikasi back-end (dibaca dari environment variable)."""
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent


class Config:
    # Kunci untuk menandatangani token login. WAJIB diganti di server produksi.
    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-secret-ganti-di-produksi")

    # Lokasi file data.json. Di arsitektur Soal 5 file ini berada di Amazon EFS
    # (misal /mnt/efs/data.json) sehingga semua instance back-end memakai data yang sama.
    DATA_FILE = os.environ.get("DATA_FILE", str(BASE_DIR / "data" / "data.json"))

    # Origin front-end yang diizinkan memanggil API (CORS). Pisahkan dengan koma.
    CORS_ORIGINS = os.environ.get("CORS_ORIGINS", "*")

    # Zona waktu kampus. Server EC2 biasanya UTC, jadi zona waktu ditetapkan eksplisit.
    TIMEZONE = os.environ.get("APP_TIMEZONE", "Asia/Jakarta")

    # Masa berlaku token (detik).
    TOKEN_TTL = int(os.environ.get("TOKEN_TTL", 60 * 60 * 24))  # 1 hari
    TOKEN_TTL_REMEMBER = int(os.environ.get("TOKEN_TTL_REMEMBER", 60 * 60 * 24 * 7))  # 7 hari

    # Jam operasional ruangan.
    OPEN_TIME = os.environ.get("OPEN_TIME", "07:00")
    CLOSE_TIME = os.environ.get("CLOSE_TIME", "21:00")
