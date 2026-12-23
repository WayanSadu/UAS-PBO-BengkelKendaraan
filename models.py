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


class Kendaraan(ABC):
    """Abstraksi kendaraan; tarif jasa wajib ditentukan class turunannya."""

    def __init__(self, plat_nomor, merek, pelanggan_kode):
        self.__plat_nomor = validasi_teks(plat_nomor, "Plat nomor").upper()
        self.merek = merek
        self.pelanggan_kode = pelanggan_kode

    @property
    def plat_nomor(self):
        return self.__plat_nomor

    @property
    def merek(self):
        return self.__merek

    @merek.setter
    def merek(self, nilai):
        self.__merek = validasi_teks(nilai, "Merek kendaraan")

    @property
    def pelanggan_kode(self):
        return self.__pelanggan_kode

    @pelanggan_kode.setter
    def pelanggan_kode(self, nilai):
        self.__pelanggan_kode = validasi_teks(nilai, "Kode pemilik").upper()

    @property
    def jenis(self):
        return type(self).__name__.lower()

    @abstractmethod
    def tarif_jasa(self, layanan):
        """Turunan wajib menentukan tarif untuk jenis kendaraannya."""
        raise NotImplementedError

    @classmethod
    def dari_data(cls, plat_nomor, merek, pelanggan_kode):
        return cls(plat_nomor, merek, pelanggan_kode)

    def __str__(self):
        return f"{type(self).__name__} {self.plat_nomor}"

    def __eq__(self, lain):
        return type(self) is type(lain) and self.plat_nomor == lain.plat_nomor


class Motor(Kendaraan):
    """Tarif motor sama dengan tarif dasar layanan."""

    FAKTOR_JASA = 1

    def tarif_jasa(self, layanan):
        if not isinstance(layanan, Layanan):
            raise DataTidakValidError("Objek layanan tidak valid.")
        return layanan.tarif_dasar * self.FAKTOR_JASA


class Mobil(Kendaraan):
    """Tarif mobil dua kali tarif dasar, mengikuti aturan proyek UTS."""

    FAKTOR_JASA = 2

    def tarif_jasa(self, layanan):
        if not isinstance(layanan, Layanan):
            raise DataTidakValidError("Objek layanan tidak valid.")
        return layanan.tarif_dasar * self.FAKTOR_JASA  


    class RincianWorkOrder:
    """Rincian milik work order; simpan harga saat transaksi dilakukan.

    Method berawalan _ dipakai oleh WorkOrder. Service menambahkan rincian
    melalui WorkOrder.tambah_layanan() dan WorkOrder.pakai_suku().
    """

    def __init__(self):
        self.__jasa = []
        self.__suku = []

    @property
    def jasa(self):
        """Tuple (objek layanan, tarif tersimpan); tidak bisa di-append dari luar."""
        return tuple(self.__jasa)

    @property
    def suku(self):
        """Tuple (objek suku cadang, jumlah, harga satuan tersimpan)."""
        return tuple(self.__suku)

    def _tambah_jasa(self, layanan, tarif):
        if not isinstance(layanan, Layanan):
            raise DataTidakValidError("Objek layanan tidak valid.")
        validasi_bilangan(tarif, "Tarif jasa")
        self.__jasa.append((layanan, tarif))

    def _tambah_suku(self, suku, jumlah):
        if not isinstance(suku, SukuCadang):
            raise DataTidakValidError("Objek suku cadang tidak valid.")
        suku.ambil(jumlah)
        self.__suku.append((suku, jumlah, suku.harga))

    @classmethod
    def dari_data(cls, jasa=(), suku=()):
        """Pulihkan rincian tersimpan tanpa mengurangi stok untuk kedua kali.

        jasa: iterable (Layanan, tarif_tersimpan).
        suku: iterable (SukuCadang, jumlah, harga_satuan_tersimpan).
        """
        rincian = cls()
        for layanan, tarif in jasa:
            rincian._tambah_jasa(layanan, tarif)
        for barang, jumlah, harga in suku:
            if not isinstance(barang, SukuCadang):
                raise DataTidakValidError("Objek suku cadang tidak valid.")
            validasi_bilangan(jumlah, "Jumlah suku cadang")
            validasi_bilangan(harga, "Harga satuan tersimpan")
            # Stok sudah dikurangi saat transaksi awal, bukan saat membaca data.
            rincian.__suku.append((barang, jumlah, harga))
        return rincian

    def subtotal_jasa(self):
        return sum(tarif for _, tarif in self.jasa)

    def subtotal_suku(self):
        return sum(jumlah * harga for _, jumlah, harga in self.suku)


class DiskonJasaMixin:
    """Perilaku tambahan: diskon member hanya berlaku pada subtotal jasa."""

    PERSEN_MEMBER = 10

    def hitung_diskon(self, jasa, member):
        validasi_bilangan(jasa, "Subtotal jasa", minimum=0)
        if type(member) is not bool:
            raise DataTidakValidError("Status member harus True atau False.")
        return jasa * self.PERSEN_MEMBER // 100 if member else 0      