"""Model bengkel: objek, validasi data, dan perhitungan biaya.

Modul ini dapat dipakai oleh service tanpa membaca input atau mengakses database.
Contoh penggunaan yang bisa dijalankan tersedia di demo_models.py.
"""

from abc import ABC, abstractmethod

from exceptions import AturanBisnisError, DataTidakValidError, StokTidakCukupError


def validasi_teks(nilai, nama_field):
    """Tolak teks kosong; rapikan spasi di awal dan akhir."""
    if not isinstance(nilai, str) or not nilai.strip():
        raise DataTidakValidError(f"{nama_field} wajib diisi dengan teks.")
    return nilai.strip()


def validasi_bilangan(nilai, nama_field, minimum=1):
    """Tolak nilai pecahan, teks angka, dan bool (True/False)."""
    if type(nilai) is not int or nilai < minimum:
        raise DataTidakValidError(
            f"{nama_field} harus bilangan bulat minimal {minimum}."
        )
    return nilai


class DataBerkode:
    """Kode menjadi identitas tetap, sedangkan nama dapat divalidasi ulang."""

    def __init__(self, kode, nama):
        self.__kode = validasi_teks(kode, "Kode").upper()
        self.nama = nama

    @property
    def kode(self):
        return self.__kode

    @property
    def nama(self):
        return self.__nama

    @nama.setter
    def nama(self, nilai):
        self.__nama = validasi_teks(nilai, "Nama")


class Pelanggan(DataBerkode):
    """Pelanggan bengkel beserta status keanggotaannya."""

    def __init__(self, kode, nama, member=False):
        super().__init__(kode, nama)
        self.member = member

    @property
    def member(self):
        return self.__member

    @member.setter
    def member(self, nilai):
        if type(nilai) is not bool:
            raise DataTidakValidError("Status member harus True atau False.")
        self.__member = nilai


class Mekanik(DataBerkode):
    """Mewarisi kode dan nama dari DataBerkode tanpa atribut tambahan."""