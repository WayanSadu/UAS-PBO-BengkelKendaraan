import sqlite3

from database import Database


class PelangganRepository:
    def __init__(self, database):
        self.koneksi = database.koneksi

    def tambah(self, kode, nama, member=False):
        query = """
            INSERT INTO pelanggan (kode, nama, member)
            VALUES (?, ?, ?)
        """

        simpan_sendiri = not self.koneksi.in_transaction

        try:
            self.koneksi.execute(query, (kode, nama, member))

            if simpan_sendiri:
                self.koneksi.commit()

        except sqlite3.Error:
            if simpan_sendiri:
                self.koneksi.rollback()
            raise


if __name__ == "__main__":
    database = None

    try:
        database = Database()
        database.buat_tabel_pelanggan()

        repository = PelangganRepository(database)
        repository.tambah("P01", "Ayu", True)

    except sqlite3.IntegrityError:
        print(
            "Data ditolak. Kode mungkin sudah digunakan "
            "atau data tidak sesuai aturan tabel."
        )
    except (sqlite3.Error, OSError) as error:
        print(f"Gagal menyimpan pelanggan: {error}")
    else:
        print("Pelanggan Ayu berhasil ditambahkan.")
    finally:
        if database is not None:
            database.tutup()