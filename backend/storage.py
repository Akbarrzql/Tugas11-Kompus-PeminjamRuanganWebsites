"""Penyimpanan data berbasis file JSON (pengganti database sesuai ketentuan proyek).

- Setiap transaksi baca-ubah-tulis dikunci dengan lock thread + file lock (fcntl),
  sehingga aman dipakai beberapa worker / instance yang me-mount file yang sama (NFS/EFS).
- Penulisan dilakukan secara atomik: tulis ke file sementara lalu os.replace().
"""
import json
import os
import tempfile
import threading
from contextlib import contextmanager
from pathlib import Path

try:
    import fcntl  # tersedia di Linux/macOS
except ImportError:  # pragma: no cover - Windows
    fcntl = None

EMPTY_DATA = {
    "meta": {"next_id": {"users": 1, "rooms": 1, "bookings": 1}},
    "users": [],
    "rooms": [],
    "bookings": [],
}


class JsonStore:
    def __init__(self, path):
        self.path = Path(path)
        self.lock_path = self.path.with_suffix(self.path.suffix + ".lock")
        self._thread_lock = threading.RLock()
        self.path.parent.mkdir(parents=True, exist_ok=True)

    # ---- locking -------------------------------------------------------
    @contextmanager
    def _locked(self, exclusive):
        with self._thread_lock:
            with open(self.lock_path, "a+") as lock_file:
                if fcntl:
                    fcntl.flock(lock_file, fcntl.LOCK_EX if exclusive else fcntl.LOCK_SH)
                try:
                    yield
                finally:
                    if fcntl:
                        fcntl.flock(lock_file, fcntl.LOCK_UN)

    # ---- raw io --------------------------------------------------------
    def _read(self):
        if not self.path.exists():
            return json.loads(json.dumps(EMPTY_DATA))
        with open(self.path, "r", encoding="utf-8") as f:
            return json.load(f)

    def _write(self, data):
        fd, tmp = tempfile.mkstemp(dir=self.path.parent, prefix=".data-", suffix=".json")
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
                f.flush()
                os.fsync(f.fileno())
            os.replace(tmp, self.path)
        except BaseException:
            if os.path.exists(tmp):
                os.remove(tmp)
            raise

    # ---- public api ----------------------------------------------------
    def exists(self):
        return self.path.exists()

    def read(self):
        """Baca seluruh data (snapshot, hanya-baca)."""
        with self._locked(exclusive=False):
            return self._read()

    @contextmanager
    def transaction(self):
        """Baca-ubah-tulis secara atomik.

        with store.transaction() as data:
            data["rooms"].append(...)
        Perubahan disimpan otomatis bila blok selesai tanpa error.
        """
        with self._locked(exclusive=True):
            data = self._read()
            yield data
            self._write(data)

    def replace_all(self, data):
        with self._locked(exclusive=True):
            self._write(data)


def next_id(data, collection):
    ids = data["meta"]["next_id"]
    value = ids.get(collection, 1)
    ids[collection] = value + 1
    return value
