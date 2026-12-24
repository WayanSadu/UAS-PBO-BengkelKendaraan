import sqlite3

from models import Mekanik
from exceptions import BengkelError, DataTidakDitemukanError, AturanBisnisError

class MekanikRepository:
    def __init__(self, database):
        self.koneksi = database.koneksi

    def tambah(self, kode, nama):
        query = """
            INSERT INTO mekanik (kode, nama)
            VALUES (?, ?)
        """

        simpan_sendiri = not self.koneksi.in_transaction

        try:
            self.koneksi.execute(query, (kode, nama))

            if simpan_sendiri:
                self.koneksi.commit()

        except sqlite3.IntegrityError as error:
            if simpan_sendiri:
                self.koneksi.rollback()

            raise AturanBisnisError(
                "Kode mekanik sudah digunakan atau "
                "data tidak sesuai aturan tabel."
            ) from error

        except sqlite3.Error:
            if simpan_sendiri:
                self.koneksi.rollback()
            raise

    def semua(self):
        query = """
            SELECT kode, nama FROM mekanik ORDER BY kode
        """
        baris = self.koneksi.execute(query).fetchall()
        daftar = []
        for kode, nama in baris:
            daftar.append(Mekanik(kode, nama))
        return daftar

    def cari(self, kode):
        query = "SELECT kode, nama FROM mekanik WHERE kode = ?"
        baris = self.koneksi.execute(query, (kode,)).fetchone()
        if baris is None:
            raise DataTidakDitemukanError(
                f"Mekanik dengan kode {kode} tidak ditemukan."
            )
        kode, nama = baris
        return Mekanik(kode, nama)

    def ubah(self, kode, nama):
        query = "UPDATE mekanik SET nama = ? WHERE kode = ?"
        simpan_sendiri = not self.koneksi.in_transaction
        try:
            hasil = self.koneksi.execute(query, (nama, kode))
            if hasil.rowcount == 0:
                raise DataTidakDitemukanError(
                    f"Mekanik dengan kode {kode} tidak ditemukan."
                )
            if simpan_sendiri:
                self.koneksi.commit()
        except (sqlite3.Error, BengkelError):
            if simpan_sendiri:
                self.koneksi.rollback()
            raise

    def hapus(self, kode):
        query = "DELETE FROM mekanik WHERE kode = ?"
        simpan_sendiri = not self.koneksi.in_transaction
        try:
            hasil = self.koneksi.execute(query, (kode,))
            if hasil.rowcount == 0:
                raise DataTidakDitemukanError(
                    f"Mekanik dengan kode {kode} tidak ditemukan."
                )
            if simpan_sendiri:
                self.koneksi.commit()
        except sqlite3.IntegrityError as error:
            if simpan_sendiri:
                self.koneksi.rollback()
            raise AturanBisnisError(
                "Mekanik tidak dapat dihapus karena masih "
                "digunakan dalam catatan servis."
            ) from error
        except (sqlite3.Error, BengkelError):
            if simpan_sendiri:
                self.koneksi.rollback()
            raise
