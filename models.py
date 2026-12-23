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


    class Layanan(DataBerkode):
    """Jenis pekerjaan servis dengan tarif dasar dalam rupiah bulat."""

    def __init__(self, kode, nama, tarif_dasar):
        super().__init__(kode, nama)
        self.tarif_dasar = tarif_dasar

    @property
    def tarif_dasar(self):
        return self.__tarif_dasar

    @tarif_dasar.setter
    def tarif_dasar(self, nilai):
        self.__tarif_dasar = validasi_bilangan(nilai, "Tarif jasa")


class SukuCadang(DataBerkode):
    """Suku cadang dengan harga positif dan stok minimal nol."""

    def __init__(self, kode, nama, harga, stok):
        super().__init__(kode, nama)
        self.harga = harga
        self.stok = stok

    @property
    def harga(self):
        return self.__harga

    @harga.setter
    def harga(self, nilai):
        self.__harga = validasi_bilangan(nilai, "Harga suku cadang")

    @property
    def stok(self):
        return self.__stok

    @stok.setter
    def stok(self, nilai):
        self.__stok = validasi_bilangan(nilai, "Stok", minimum=0)

    def ambil(self, jumlah):
        """Kurangi stok hanya setelah semua pemeriksaan berhasil."""
        validasi_bilangan(jumlah, "Jumlah suku cadang")
        if jumlah > self.stok:
            raise StokTidakCukupError(
                f"Stok {self.nama} tidak cukup: tersedia {self.stok}, diminta {jumlah}."
            )
        self.stok -= jumlah