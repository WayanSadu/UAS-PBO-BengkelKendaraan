import sqlite3

from contextlib import contextmanager
from models import Layanan, validasi_teks
from exceptions import DataTidakDitemukanError, AturanBisnisError, DataTidakValidError, PenyimpananError

class LayananRepository:
    def __init__(self, database):
        self.database = database
        self.koneksi = database.koneksi

    @staticmethod
    def _objek(baris):
        return Layanan(*baris)

    def tambah(self, kode, nama, tarif_dasar):
        objek = Layanan(kode, nama, tarif_dasar)
        query = "INSERT INTO layanan (kode, nama, tarif_dasar) VALUES (?, ?, ?)"
        with self._transaksi():
            self._sql(query, (objek.kode, objek.nama, objek.tarif_dasar))
        return objek

    def semua(self):
        query = "SELECT kode, nama, tarif_dasar FROM layanan ORDER BY kode"
        baris = self._sql(query).fetchall()
        daftar = []
        for data in baris:
            daftar.append(self._objek(data))
        return daftar

    def cari(self, kunci):
        kunci = validasi_teks(kunci, "Kode atau plat").upper()
        query = "SELECT kode, nama, tarif_dasar FROM layanan WHERE kode = ?"
        baris = self._sql(query, (kunci,)).fetchone()
        if baris is None:
            raise DataTidakDitemukanError(
                f"Data layanan dengan identitas {kunci} tidak ditemukan."
            )
        return self._objek(baris)

    def ubah(self, kode, nama, tarif_dasar):
        objek = Layanan(kode, nama, tarif_dasar)
        query = "UPDATE layanan SET nama = ?, tarif_dasar = ? WHERE kode = ?"
        with self._transaksi():
            lama = self.cari(objek.kode)
            self._sql(query, (objek.nama, objek.tarif_dasar, objek.kode))
        return objek

    def hapus(self, kunci):
        kunci = validasi_teks(kunci, "Kode atau plat").upper()
        query = "DELETE FROM layanan WHERE kode = ?"
        with self._transaksi():
            self.cari(kunci)
            self._sql(query, (kunci,))

    def _sql(self, query, parameter=()):
        """Jalankan query berparameter dan tangani kesalahan database."""
        try:
            return self.koneksi.execute(query, parameter)
        except OverflowError as error:
            raise DataTidakValidError(
                "Angka melampaui batas penyimpanan database."
            ) from error
        except sqlite3.IntegrityError as error:
            raise AturanBisnisError(
                "Data ditolak: kode sudah digunakan, data terkait tidak tersedia, "
                "atau data masih dipakai oleh catatan lain."
            ) from error
        except sqlite3.Error as error:
            raise PenyimpananError("Database gagal diakses atau disimpan.") from error

    @contextmanager
    def _transaksi(self):
        """Simpan bersama; jika gagal, batalkan seluruh perubahan."""
        try:
            if self.koneksi.in_transaction:
                # Proses pemanggil bertanggung jawab menyimpan/membatalkan.
                yield
            else:
                with self.database.transaksi():
                    yield
        except sqlite3.IntegrityError as error:
            raise AturanBisnisError("Perubahan melanggar aturan database.") from error
        except sqlite3.Error as error:
            raise PenyimpananError("Database gagal diakses atau disimpan.") from error
