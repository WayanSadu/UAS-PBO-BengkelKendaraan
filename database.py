import sqlite3
from pathlib import Path


# class Database:
#     def __init__(self):
#         folder = Path(__file__).resolve().parent / "data"
#         folder.mkdir(exist_ok=True)

#         lokasi = folder / "bengkel.db"
#         self.koneksi = sqlite3.connect(lokasi)

#     def tutup(self):
#         self.koneksi.close()


# if __name__ == "__main__":
#     database = Database()
#     database.tutup()
#     print("Database bengkel berhasil dibuat.")

class Database:
    def __init__(self):
        folder = Path(__file__).resolve().parent / "data"
        folder.mkdir(exist_ok=True)

        lokasi = folder / "bengkel.db"
        self.koneksi = sqlite3.connect(lokasi)

    def buat_tabel_pelanggan(self):
        self.koneksi.execute("""
            CREATE TABLE IF NOT EXISTS pelanggan (
                kode TEXT PRIMARY KEY NOT NULL,
                nama TEXT NOT NULL,
                member INTEGER NOT NULL DEFAULT 0
                    CHECK (member IN (0, 1))
            )
        """)
        self.koneksi.commit()

    def tutup(self):
        self.koneksi.close()
        
if __name__ == "__main__":
    database = None

    try:
        database = Database()
        database.buat_tabel_pelanggan()
    except (sqlite3.Error, OSError) as error:
        print(f"Gagal menyiapkan database: {error}")
    else:
        print("Tabel pelanggan berhasil disiapkan.")
    finally:
        if database is not None:
            database.tutup()