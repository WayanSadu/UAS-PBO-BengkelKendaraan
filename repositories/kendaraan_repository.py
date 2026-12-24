import sqlite3

from contextlib import contextmanager
from models import Motor, Mobil, validasi_teks
from exceptions import DataTidakValidError, DataTidakDitemukanError, AturanBisnisError, PenyimpananError

class KendaraanRepository:
    def __init__(self, database):
        self.database = database
        self.koneksi = database.koneksi

    @staticmethod
    def _objek(baris):
        plat, merek, jenis, pelanggan = baris
        jenis = validasi_teks(jenis, "Jenis kendaraan").lower()
        if jenis not in ("motor", "mobil"):
            raise DataTidakValidError("Jenis kendaraan harus motor atau mobil.")
        cls = Motor if jenis == "motor" else Mobil
        return cls(plat, merek, pelanggan)

    def tambah(self, plat_nomor, merek, jenis, pelanggan_kode):
        objek = self._objek((plat_nomor, merek, jenis, pelanggan_kode))
        query = "INSERT INTO kendaraan (plat_nomor, merek, jenis, pelanggan_kode) VALUES (?, ?, ?, ?)"
        with self._transaksi():
            self._sql(query, (objek.plat_nomor, objek.merek, objek.jenis, objek.pelanggan_kode))
        return objek

    def semua(self):
        query = "SELECT plat_nomor, merek, jenis, pelanggan_kode FROM kendaraan ORDER BY plat_nomor"
        baris = self._sql(query).fetchall()
        daftar = []
        for data in baris:
            daftar.append(self._objek(data))
        return daftar

    def cari(self, kunci):
        kunci = validasi_teks(kunci, "Kode atau plat").upper()
        query = "SELECT plat_nomor, merek, jenis, pelanggan_kode FROM kendaraan WHERE plat_nomor = ?"
        baris = self._sql(query, (kunci,)).fetchone()
        if baris is None:
            raise DataTidakDitemukanError(
                f"Data kendaraan dengan identitas {kunci} tidak ditemukan."
            )
        return self._objek(baris)

    def ubah(self, plat_nomor, merek, jenis, pelanggan_kode):
        objek = self._objek((plat_nomor, merek, jenis, pelanggan_kode))
        query = "UPDATE kendaraan SET merek = ?, jenis = ?, pelanggan_kode = ? WHERE plat_nomor = ?"
        with self._transaksi():
            lama = self.cari(objek.plat_nomor)
            berubah = (
                lama.jenis != objek.jenis
                or lama.pelanggan_kode != objek.pelanggan_kode
            )
            riwayat = self._sql(
                "SELECT 1 FROM work_order WHERE kendaraan_plat = ? LIMIT 1",
                (lama.plat_nomor,),
            ).fetchone()
            if berubah and riwayat is not None:
                raise AturanBisnisError(
                    "Pemilik dan jenis kendaraan yang sudah memiliki "
                    "catatan servis tidak boleh diganti."
                )
            self._sql(query, (objek.merek, objek.jenis, objek.pelanggan_kode, objek.plat_nomor))
        return objek

    def hapus(self, kunci):
        kunci = validasi_teks(kunci, "Kode atau plat").upper()
        query = "DELETE FROM kendaraan WHERE plat_nomor = ?"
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
