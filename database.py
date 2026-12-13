import sqlite3
from pathlib import Path


class Database:
    def __init__(self):
        folder = Path(__file__).resolve().parent / "data"
        folder.mkdir(exist_ok=True)

        lokasi = folder / "bengkel.db"
        self.koneksi = sqlite3.connect(lokasi)

    def tutup(self):
        self.koneksi.close()


if __name__ == "__main__":
    database = Database()
    database.tutup()
    print("Database bengkel berhasil dibuat.")