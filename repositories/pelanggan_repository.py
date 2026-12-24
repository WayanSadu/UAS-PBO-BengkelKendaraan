import sqlite3

from models import Pelanggan
from exceptions import BengkelError, DataTidakDitemukanError, AturanBisnisError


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

    def semua(self):
        query = """
            SELECT kode, nama, member
            FROM pelanggan
            ORDER BY kode
        """

        baris = self.koneksi.execute(query).fetchall()
        daftar = []

        for kode, nama, member in baris:
            pelanggan = Pelanggan(kode, nama, bool(member))
            daftar.append(pelanggan)

        return daftar

    def cari(self, kode):
        query = """
            SELECT kode, nama, member
            FROM pelanggan
            WHERE kode = ?
        """

        baris = self.koneksi.execute(query, (kode,)).fetchone()

        if baris is None:
            raise DataTidakDitemukanError(
                f"Pelanggan dengan kode {kode} tidak ditemukan."
            )

        kode, nama, member = baris
        return Pelanggan(kode, nama, bool(member))

    def ubah(self, kode, nama, member):
        query = """
            UPDATE pelanggan
            SET nama = ?, member = ?
            WHERE kode = ?
        """

        simpan_sendiri = not self.koneksi.in_transaction

        try:
            hasil = self.koneksi.execute(
                query, (nama, member, kode)
            )

            if hasil.rowcount == 0:
                raise DataTidakDitemukanError(
                    f"Pelanggan dengan kode {kode} tidak ditemukan."
                )

            if simpan_sendiri:
                self.koneksi.commit()

        except (sqlite3.Error, BengkelError):
            if simpan_sendiri:
                self.koneksi.rollback()
            raise

    def hapus(self, kode):
        query = "DELETE FROM pelanggan WHERE kode = ?"
        simpan_sendiri = not self.koneksi.in_transaction

        try:
            hasil = self.koneksi.execute(query, (kode,))

            if hasil.rowcount == 0:
                raise DataTidakDitemukanError(
                    f"Pelanggan dengan kode {kode} tidak ditemukan."
                )

            if simpan_sendiri:
                self.koneksi.commit()

        except sqlite3.IntegrityError as error:
            if simpan_sendiri:
                self.koneksi.rollback()

            raise AturanBisnisError(
                "Pelanggan tidak dapat dihapus karena "
                "masih digunakan oleh data lain."
            ) from error

        except (sqlite3.Error, BengkelError):
            if simpan_sendiri:
                self.koneksi.rollback()
            raise