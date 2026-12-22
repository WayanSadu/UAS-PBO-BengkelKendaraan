from contextlib import nullcontext

from exceptions import AturanBisnisError, BengkelError, DataTidakValidError
from models import Pelanggan, Mekanik, Layanan, SukuCadang, Motor, Mobil, WorkOrder


class FiturBelumSiapError(BengkelError):
    """Bagian penyimpanan yang diperlukan belum tersedia."""


KOLOM = {
    "pelanggan": ("kode", "nama", "member"),
    "mekanik": ("kode", "nama"),
    "layanan": ("kode", "nama", "tarif_dasar"),
    "suku_cadang": ("kode", "nama", "harga", "stok"),
    "kendaraan": ("plat_nomor", "merek", "jenis", "pelanggan_kode"),
}


class BengkelService:
    def __init__(self, database, repository):
        self.database = database
        self.repository = repository

    def pastikan_fitur(self, jenis, method):
        repo = self.repository.get(jenis)
        if repo is None or not callable(getattr(repo, method, None)):
            raise FiturBelumSiapError(
                "Fitur ini sedang disiapkan. Silakan pilih fitur lain."
            )
        return repo

    def _transaksi(self, wajib=False):
        transaksi = getattr(self.database, "transaksi", None)
        if callable(transaksi):
            return transaksi()

        if wajib:
            raise FiturBelumSiapError(
                "Pemrosesan servis sedang disiapkan."
            )

        return nullcontext()

    @staticmethod
    def _kunci(nilai):
        if not isinstance(nilai, str) or not nilai.strip():
            raise DataTidakValidError("Kode atau plat wajib diisi.")
        return nilai.strip().upper()

    @staticmethod
    def _id(nilai):
        if isinstance(nilai, str):
            nilai = nilai.strip().upper()
            if nilai.startswith("WO"):
                nilai = nilai[2:]

            if not nilai.isascii() or not nilai.isdigit():
                raise DataTidakValidError(
                    "Nomor servis harus berupa angka atau WO diikuti angka."
                )

            nilai = int(nilai)

        if type(nilai) is not int or nilai <= 0:
            raise DataTidakValidError(
                "Nomor servis harus lebih besar dari nol."
            )

        return nilai
