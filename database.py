import sqlite3
from pathlib import Path
from contextlib import contextmanager

class Database:
    def __init__(self):
        folder = Path(__file__).resolve().parent / "data"
        folder.mkdir(exist_ok=True)

        lokasi = folder / "bengkel.db"
        self.koneksi = sqlite3.connect(lokasi)
        self.koneksi.execute("PRAGMA foreign_keys = ON")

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

    def buat_tabel_kendaraan(self):
        self.koneksi.execute("""
            CREATE TABLE IF NOT EXISTS kendaraan (
                plat_nomor TEXT PRIMARY KEY NOT NULL,
                merek TEXT NOT NULL,
                jenis TEXT NOT NULL
                    CHECK (jenis IN ('motor', 'mobil')),
                pelanggan_kode TEXT NOT NULL,
                FOREIGN KEY (pelanggan_kode)
                    REFERENCES pelanggan(kode)
                    ON DELETE RESTRICT
            )
        """)
        self.koneksi.commit()

    def buat_tabel_mekanik(self):
        self.koneksi.execute("""
            CREATE TABLE IF NOT EXISTS mekanik (
                kode TEXT PRIMARY KEY NOT NULL,
                nama TEXT NOT NULL
            )
        """)
        self.koneksi.commit()

    def buat_tabel_layanan(self):
        self.koneksi.execute("""
            CREATE TABLE IF NOT EXISTS layanan (
                kode TEXT PRIMARY KEY NOT NULL,
                nama TEXT NOT NULL,
                tarif_dasar INTEGER NOT NULL
                    CHECK (tarif_dasar > 0)
            )
        """)
        self.koneksi.commit()

    def buat_tabel_suku_cadang(self):
        self.koneksi.execute("""
            CREATE TABLE IF NOT EXISTS suku_cadang (
                kode TEXT PRIMARY KEY NOT NULL,
                nama TEXT NOT NULL,
                harga INTEGER NOT NULL CHECK (harga > 0),
                stok INTEGER NOT NULL DEFAULT 0 CHECK (stok >= 0)
            )
        """)
        self.koneksi.commit()

    def buat_tabel_work_order(self):
        self.koneksi.execute("""
            CREATE TABLE IF NOT EXISTS work_order (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                pelanggan_kode TEXT NOT NULL,
                kendaraan_plat TEXT NOT NULL,
                mekanik_kode TEXT NOT NULL,

                status TEXT NOT NULL DEFAULT 'antre'
                    CHECK (
                        status IN (
                            'antre',
                            'dikerjakan',
                            'selesai',
                            'dibayar'
                        )
                    ),

                member_saat_transaksi INTEGER NOT NULL
                    CHECK (member_saat_transaksi IN (0, 1)),

                FOREIGN KEY (pelanggan_kode)
                    REFERENCES pelanggan(kode)
                    ON DELETE RESTRICT,

                FOREIGN KEY (kendaraan_plat)
                    REFERENCES kendaraan(plat_nomor)
                    ON DELETE RESTRICT,

                FOREIGN KEY (mekanik_kode)
                    REFERENCES mekanik(kode)
                    ON DELETE RESTRICT
            )
        """)
        self.koneksi.commit()
    
    def buat_tabel_rincian_jasa(self):
        self.koneksi.execute("""
            CREATE TABLE IF NOT EXISTS rincian_jasa (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                work_order_id INTEGER NOT NULL,
                layanan_kode TEXT NOT NULL,
                tarif INTEGER NOT NULL CHECK (tarif > 0),

                FOREIGN KEY (work_order_id)
                    REFERENCES work_order(id)
                    ON DELETE CASCADE,

                FOREIGN KEY (layanan_kode)
                    REFERENCES layanan(kode)
                    ON DELETE RESTRICT
            )
        """)
        self.koneksi.commit()
    
    def buat_tabel_rincian_suku(self):
        self.koneksi.execute("""
            CREATE TABLE IF NOT EXISTS rincian_suku (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                work_order_id INTEGER NOT NULL,
                suku_kode TEXT NOT NULL,
                jumlah INTEGER NOT NULL CHECK (jumlah > 0),
                harga_satuan INTEGER NOT NULL
                    CHECK (harga_satuan > 0),

                FOREIGN KEY (work_order_id)
                    REFERENCES work_order(id)
                    ON DELETE CASCADE,

                FOREIGN KEY (suku_kode)
                    REFERENCES suku_cadang(kode)
                    ON DELETE RESTRICT
            )
        """)
        self.koneksi.commit()

    def buat_tabel(self):
        self.buat_tabel_pelanggan()
        self.buat_tabel_kendaraan()
        self.buat_tabel_mekanik()
        self.buat_tabel_layanan()
        self.buat_tabel_suku_cadang()
        self.buat_tabel_work_order()
        self.buat_tabel_rincian_jasa()
        self.buat_tabel_rincian_suku()

    @contextmanager
    def transaksi(self):
        if self.koneksi.in_transaction:
            raise sqlite3.ProgrammingError(
                "Transaksi database sudah berjalan."
            )

        self.koneksi.execute("BEGIN IMMEDIATE")

        try:
            yield
            self.koneksi.commit()
        except BaseException:
            self.koneksi.rollback()
            raise
    
    def tutup(self):
        self.koneksi.close()
        
if __name__ == "__main__":
    database = None

    try:
        database = Database()
        database.buat_tabel()

    except (sqlite3.Error, OSError) as error:
        print(f"Gagal menyiapkan database: {error}")
    else:
        print("Tabel database berhasil disiapkan.")
    finally:
        if database is not None:
            database.tutup()