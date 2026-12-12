"""Konfigurasi aplikasi back-end (dibaca dari environment variable)."""
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent

# Twelve-Factor III (Config): semua konfigurasi berasal dari environment variable.
# Saat pengembangan lokal, nilai dibaca dari file backend/.env (tidak masuk Git).
# Di server, environment variable yang sudah ada (EnvironmentFile systemd, export,
# panel hosting) selalu menang atas isi .env.
try:
    from dotenv import load_dotenv

    load_dotenv(BASE_DIR / ".env", override=False)
except ImportError:  # python-dotenv hanya untuk kemudahan dev; produksi cukup env var
    pass

DEFAULT_SECRET = "dev-secret-ganti-di-produksi"


class Config:
    # Kunci untuk menandatangani token login. WAJIB diganti di server produksi.
    SECRET_KEY = os.environ.get("SECRET_KEY", DEFAULT_SECRET)

    # development | production. Pada production, back-end menolak jalan tanpa SECRET_KEY.
    APP_ENV = os.environ.get("APP_ENV", "development")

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


def validate(config=Config):
    """Hentikan aplikasi bila konfigurasi produksi tidak aman."""
    if config.APP_ENV == "production" and config.SECRET_KEY == DEFAULT_SECRET:
        raise RuntimeError("APP_ENV=production wajib diisi SECRET_KEY sendiri (lihat backend/.env.example).")
