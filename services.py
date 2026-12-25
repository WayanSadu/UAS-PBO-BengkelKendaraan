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

    @staticmethod
    def _model(jenis, data):
        pembuat = {
            "pelanggan": Pelanggan,
            "mekanik": Mekanik,
            "layanan": Layanan,
            "suku_cadang": SukuCadang
        }

        if jenis == "kendaraan":
            tipe = data.get("jenis")

            if tipe not in ("motor", "mobil"):
                raise DataTidakValidError(
                    "Jenis kendaraan harus motor atau mobil."
                )

            cls = Motor if tipe == "motor" else Mobil

            return cls(
                data["plat_nomor"],
                data["merek"],
                data["pelanggan_kode"]
            )

        if jenis not in pembuat:
            raise DataTidakValidError("Jenis data tidak dikenal.")

        return pembuat[jenis](**data)

    @staticmethod
    def _nilai(jenis, objek):
        return tuple(
            getattr(objek, nama)
            for nama in KOLOM[jenis]
        )

    def semua(self, jenis):
        return self.pastikan_fitur(jenis, "semua").semua()

    def cari(self, jenis, kunci):
        kunci = (
            self._id(kunci)
            if jenis == "work_order"
            else self._kunci(kunci)
        )

        return self.pastikan_fitur(jenis, "cari").cari(kunci)

    def tambah(self, jenis, data):
        repo = self.pastikan_fitur(jenis, "tambah")
        objek = self._model(jenis, data)

        with self._transaksi():
            if jenis == "kendaraan":
                self.cari("pelanggan", objek.pelanggan_kode)

            repo.tambah(*self._nilai(jenis, objek))

        return objek

    def ubah(self, jenis, kunci, data):
        repo = self.pastikan_fitur(jenis, "ubah")
        kunci = self._kunci(kunci)
        objek = self._model(jenis, data)

        if self._nilai(jenis, objek)[0] != kunci:
            raise AturanBisnisError(
                "Identitas data tidak boleh diganti."
            )

        with self._transaksi():
            lama = self.cari(jenis, kunci)

            if jenis == "kendaraan":
                self.cari("pelanggan", objek.pelanggan_kode)

                berubah = (
                    lama.jenis != objek.jenis
                    or lama.pelanggan_kode != objek.pelanggan_kode
                )

                if berubah:
                    wo_repo = self.pastikan_fitur(
                        "work_order", "menggunakan_kendaraan"
                    )

                    if wo_repo.menggunakan_kendaraan(kunci):
                        raise AturanBisnisError(
                            "Pemilik dan jenis kendaraan yang sudah "
                            "diservis tidak boleh diganti."
                        )

            repo.ubah(*self._nilai(jenis, objek))

        return objek

    def hapus(self, jenis, kunci):
        repo = self.pastikan_fitur(jenis, "hapus")
        kunci = self._kunci(kunci)

        with self._transaksi():
            self.cari(jenis, kunci)
            # Repository/foreign key menolak data master
            # yang masih digunakan.
            repo.hapus(kunci)

    def cari_pelanggan(self, nama):
        if not isinstance(nama, str) or not nama.strip():
            raise DataTidakValidError(
                "Nama pencarian wajib diisi."
            )

        nama = nama.strip().casefold()

        return [
            p for p in self.semua("pelanggan")
            if nama in p.nama.casefold()
        ]

    def kendaraan_pelanggan(self, kode):
        kode = self._kunci(kode)

        return [
            k for k in self.semua("kendaraan")
            if k.pelanggan_kode == kode
        ]
    
    def buat_servis(self, kode, plat, mekanik):
        repo = self.pastikan_fitur("work_order", "tambah")

        with self._transaksi(wajib=True):
            wo = WorkOrder(
                self.cari("pelanggan", kode),
                self.cari("kendaraan", plat),
                self.cari("mekanik", mekanik)
            )

            return repo.tambah(wo)

    def ubah_status(self, nomor, tujuan):
        repo = self.pastikan_fitur("work_order", "ubah_status")

        with self._transaksi(wajib=True):
            wo = self.cari("work_order", nomor)
            wo.ubah_status(tujuan)
            repo.ubah_status(wo.id, wo.status)

        return wo

    def tambah_layanan(self, nomor, kode):
        repo = self.pastikan_fitur("work_order", "tambah_jasa")

        with self._transaksi(wajib=True):
            wo = self.cari("work_order", nomor)
            layanan = self.cari("layanan", kode)

            wo.tambah_layanan(layanan)

            repo.tambah_jasa(
                wo.id,
                layanan.kode,
                wo.rincian.jasa[-1][1]
            )

        return wo

    def pakai_suku(self, nomor, kode, jumlah):
        repo = self.pastikan_fitur("work_order", "tambah_suku")
        suku_repo = self.pastikan_fitur("suku_cadang", "ubah")

        with self._transaksi(wajib=True):
            wo = self.cari("work_order", nomor)
            suku = self.cari("suku_cadang", kode)

            wo.pakai_suku(suku, jumlah)

            suku_repo.ubah(*self._nilai("suku_cadang", suku))

            repo.tambah_suku(
                wo.id,
                suku.kode,
                jumlah,
                suku.harga
            )

        return wo

    def hapus_servis(self, nomor):
        repo = self.pastikan_fitur("work_order", "hapus")

        with self._transaksi(wajib=True):
            wo = self.cari("work_order", nomor)

            if (
                wo.status != "antre"
                or wo.rincian.jasa
                or wo.rincian.suku
            ):
                raise AturanBisnisError(
                    "Hanya servis yang masih antre dan tanpa "
                    "rincian boleh dihapus."
                )

            repo.hapus(wo.id)

    def ubah_servis(self, nomor, kode, plat, mekanik):
        repo = self.pastikan_fitur("work_order", "ubah")

        with self._transaksi(wajib=True):
            hasil = repo.ubah(
                self._id(nomor),
                self._kunci(kode),
                self._kunci(plat),
                self._kunci(mekanik)
            )

        return hasil

    def rincian_jasa(self, nomor):
        repo = self.pastikan_fitur("work_order", "rincian_jasa")
        return repo.rincian_jasa(self._id(nomor))

    def rincian_suku(self, nomor):
        repo = self.pastikan_fitur("work_order", "rincian_suku")
        return repo.rincian_suku(self._id(nomor))

    def _pastikan_rincian(self, nomor, nomor_rincian, method):
        wo = self.cari("work_order", nomor)
        repo = self.pastikan_fitur("work_order", method)

        rincian = getattr(repo, method)(
            self._id(nomor_rincian)
        )

        if rincian["work_order_id"] != wo.id:
            raise AturanBisnisError(
                "ID rincian bukan milik catatan servis yang dipilih."
            )

        return rincian

    def ubah_jasa(self, nomor, nomor_rincian, kode):
        repo = self.pastikan_fitur("work_order", "ubah_jasa")

        with self._transaksi(wajib=True):
            rincian = self._pastikan_rincian(
                nomor, nomor_rincian, "cari_rincian_jasa"
            )

            repo.ubah_jasa(rincian["id"], self._kunci(kode))

            return self.cari("work_order", nomor)

    def hapus_jasa(self, nomor, nomor_rincian):
        repo = self.pastikan_fitur("work_order", "hapus_jasa")

        with self._transaksi(wajib=True):
            rincian = self._pastikan_rincian(
                nomor, nomor_rincian, "cari_rincian_jasa"
            )

            repo.hapus_jasa(rincian["id"])

            return self.cari("work_order", nomor)

    def ubah_suku(self, nomor, nomor_rincian, kode, jumlah):
        repo = self.pastikan_fitur("work_order", "ubah_suku")

        with self._transaksi(wajib=True):
            rincian = self._pastikan_rincian(
                nomor, nomor_rincian, "cari_rincian_suku"
            )

            repo.ubah_suku(
                rincian["id"], self._kunci(kode), jumlah
            )

            return self.cari("work_order", nomor)

    def hapus_suku(self, nomor, nomor_rincian):
        repo = self.pastikan_fitur("work_order", "hapus_suku")

        with self._transaksi(wajib=True):
            rincian = self._pastikan_rincian(
                nomor, nomor_rincian, "cari_rincian_suku"
            )

            repo.hapus_suku(rincian["id"])

            return self.cari("work_order", nomor)
    
    def tutup(self):
        self.database.tutup()
