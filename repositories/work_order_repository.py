import sqlite3

from contextlib import contextmanager
from models import WorkOrder, validasi_teks, validasi_bilangan
from exceptions import DataTidakDitemukanError, AturanBisnisError, DataTidakValidError, PenyimpananError

from .pelanggan_repository import PelangganRepository
from .mekanik_repository import MekanikRepository
from .kendaraan_repository import KendaraanRepository
from .layanan_repository import LayananRepository
from .suku_cadang_repository import SukuCadangRepository

class WorkOrderRepository:
    def __init__(self, database):
        self.database = database
        self.koneksi = database.koneksi
        self.pelanggan = PelangganRepository(database)
        self.mekanik = MekanikRepository(database)
        self.kendaraan = KendaraanRepository(database)
        self.layanan = LayananRepository(database)
        self.suku = SukuCadangRepository(database)

    def _header(self, nomor):
        nomor = self._id(nomor)
        baris = self._sql(
            "SELECT id, pelanggan_kode, kendaraan_plat, mekanik_kode, status, "
            "member_saat_transaksi FROM work_order WHERE id = ?", (nomor,),
        ).fetchone()
        if baris is None:
            raise DataTidakDitemukanError(f"Catatan servis {nomor} tidak ditemukan.")
        return baris

    def cari(self, nomor):
        nomor, pelanggan, plat, mekanik, status, member = self._header(nomor)
        jasa = self._sql("SELECT layanan_kode, tarif FROM rincian_jasa WHERE work_order_id = ? ORDER BY id", (nomor,)).fetchall()
        suku = self._sql("SELECT suku_kode, jumlah, harga_satuan FROM rincian_suku WHERE work_order_id = ? ORDER BY id", (nomor,)).fetchall()
        return WorkOrder.dari_data(
            self.pelanggan.cari(pelanggan), self.kendaraan.cari(plat), self.mekanik.cari(mekanik),
            nomor, status, bool(member),
            [(self.layanan.cari(k), t) for k, t in jasa],
            [(self.suku.cari(k), j, h) for k, j, h in suku],
        )

    def semua(self):
        nomor = self._sql("SELECT id FROM work_order ORDER BY id").fetchall()
        return [self.cari(n[0]) for n in nomor]

    def tambah(self, wo):
        if not isinstance(wo, WorkOrder):
            raise DataTidakValidError("Objek work order tidak valid.")
        if wo.id is not None or wo.status != "antre" or wo.rincian.jasa or wo.rincian.suku:
            raise AturanBisnisError("Catatan baru harus antre, belum tersimpan, dan tanpa rincian.")
        with self._transaksi():
            baru = WorkOrder(self.pelanggan.cari(wo.pelanggan.kode),
                             self.kendaraan.cari(wo.kendaraan.plat_nomor),
                             self.mekanik.cari(wo.mekanik.kode))
            cursor = self._sql(
                "INSERT INTO work_order (pelanggan_kode, kendaraan_plat, mekanik_kode, status, member_saat_transaksi) VALUES (?, ?, ?, ?, ?)",
                (baru.pelanggan.kode, baru.kendaraan.plat_nomor, baru.mekanik.kode,
                 baru.status, baru.member_saat_transaksi),
            )
            return self.cari(cursor.lastrowid)

    def ubah(self, nomor, pelanggan_kode, kendaraan_plat, mekanik_kode):
        """Koreksi header hanya saat antre dan belum mempunyai rincian."""
        with self._transaksi():
            lama = self.cari(nomor)
            if lama.status != "antre" or lama.rincian.jasa or lama.rincian.suku:
                raise AturanBisnisError("Data utama servis hanya dapat diubah ketika masih antre tanpa rincian.")
            baru = WorkOrder(self.pelanggan.cari(self._kunci(pelanggan_kode)),
                             self.kendaraan.cari(kendaraan_plat),
                             self.mekanik.cari(self._kunci(mekanik_kode)))
            member = (lama.member_saat_transaksi if lama.pelanggan.kode == baru.pelanggan.kode
                      else baru.member_saat_transaksi)
            self._sql("UPDATE work_order SET pelanggan_kode = ?, kendaraan_plat = ?, mekanik_kode = ?, member_saat_transaksi = ? WHERE id = ?",
                      (baru.pelanggan.kode, baru.kendaraan.plat_nomor, baru.mekanik.kode, member, lama.id))
            return self.cari(lama.id)

    def ubah_status(self, nomor, status):
        with self._transaksi():
            wo = self.cari(nomor)
            wo.ubah_status(status)
            self._sql("UPDATE work_order SET status = ? WHERE id = ?", (wo.status, wo.id))
            return wo

    def hapus(self, nomor):
        with self._transaksi():
            wo = self.cari(nomor)
            if wo.status != "antre" or wo.rincian.jasa or wo.rincian.suku:
                raise AturanBisnisError("Hanya catatan antre tanpa rincian yang boleh dihapus.")
            self._sql("DELETE FROM work_order WHERE id = ?", (wo.id,))

    def menggunakan_kendaraan(self, plat):
        return self._sql("SELECT 1 FROM work_order WHERE kendaraan_plat = ? LIMIT 1", (self._kunci(plat),)).fetchone() is not None

    def _dikerjakan(self, nomor):
        wo = self.cari(nomor)
        if wo.status != "dikerjakan":
            raise AturanBisnisError("Rincian hanya dapat ditambah, diubah, atau dihapus saat servis dikerjakan.")
        return wo

    def rincian_jasa(self, nomor):
        nomor = self._header(nomor)[0]
        rows = self._sql("SELECT id, work_order_id, layanan_kode, tarif FROM rincian_jasa WHERE work_order_id = ? ORDER BY id", (nomor,)).fetchall()
        return [dict(zip(("id", "work_order_id", "layanan_kode", "tarif"), r)) for r in rows]

    def cari_rincian_jasa(self, nomor_rincian):
        row = self._sql("SELECT id, work_order_id, layanan_kode, tarif FROM rincian_jasa WHERE id = ?", (self._id(nomor_rincian),)).fetchone()
        if row is None:
            raise DataTidakDitemukanError("Rincian jasa tidak ditemukan.")
        return dict(zip(("id", "work_order_id", "layanan_kode", "tarif"), row))

    def tambah_jasa(self, nomor, layanan_kode, tarif=None):
        with self._transaksi():
            wo = self._dikerjakan(nomor)
            layanan = self.layanan.cari(layanan_kode)
            seharusnya = wo.kendaraan.tarif_jasa(layanan)
            if tarif is not None:
                validasi_bilangan(tarif, "Tarif jasa")
                if tarif != seharusnya:
                    raise AturanBisnisError("Tarif harus sesuai jenis kendaraan dan layanan saat ditambahkan.")
            cursor = self._sql("INSERT INTO rincian_jasa (work_order_id, layanan_kode, tarif) VALUES (?, ?, ?)",
                               (wo.id, layanan.kode, seharusnya))
            return cursor.lastrowid

    def ubah_jasa(self, nomor_rincian, layanan_kode):
        with self._transaksi():
            rincian = self.cari_rincian_jasa(nomor_rincian)
            wo = self._dikerjakan(rincian["work_order_id"])
            layanan = self.layanan.cari(layanan_kode)
            tarif = wo.kendaraan.tarif_jasa(layanan)
            self._sql("UPDATE rincian_jasa SET layanan_kode = ?, tarif = ? WHERE id = ?",
                      (layanan.kode, tarif, rincian["id"]))
            return self.cari_rincian_jasa(rincian["id"])

    def hapus_jasa(self, nomor_rincian):
        with self._transaksi():
            rincian = self.cari_rincian_jasa(nomor_rincian)
            self._dikerjakan(rincian["work_order_id"])
            self._sql("DELETE FROM rincian_jasa WHERE id = ?", (rincian["id"],))

    def rincian_suku(self, nomor):
        nomor = self._header(nomor)[0]
        rows = self._sql("SELECT id, work_order_id, suku_kode, jumlah, harga_satuan FROM rincian_suku WHERE work_order_id = ? ORDER BY id", (nomor,)).fetchall()
        return [dict(zip(("id", "work_order_id", "suku_kode", "jumlah", "harga_satuan"), r)) for r in rows]

    def cari_rincian_suku(self, nomor_rincian):
        row = self._sql("SELECT id, work_order_id, suku_kode, jumlah, harga_satuan FROM rincian_suku WHERE id = ?", (self._id(nomor_rincian),)).fetchone()
        if row is None:
            raise DataTidakDitemukanError("Rincian suku cadang tidak ditemukan.")
        return dict(zip(("id", "work_order_id", "suku_kode", "jumlah", "harga_satuan"), row))

    def tambah_suku(self, nomor, suku_kode, jumlah, harga_satuan):
        """Penulis rincian untuk service yang SUDAH mengurangi stok di transaksi sama.

        Untuk pemakaian langsung gunakan pakai_suku(), agar stok ikut ditangani.
        Kontrak ini mempertahankan kecocokan service paket anggota 3.
        """
        if not self.koneksi.in_transaction:
            raise AturanBisnisError("Gunakan pakai_suku untuk mencatat barang beserta pengurangan stok.")
        validasi_bilangan(jumlah, "Jumlah barang")
        validasi_bilangan(harga_satuan, "Harga satuan")
        wo = self._dikerjakan(nomor)
        barang = self.suku.cari(suku_kode)
        if harga_satuan != barang.harga:
            raise AturanBisnisError("Harga satuan harus sesuai harga saat barang dipakai.")
        cursor = self._sql("INSERT INTO rincian_suku (work_order_id, suku_kode, jumlah, harga_satuan) VALUES (?, ?, ?, ?)",
                           (wo.id, barang.kode, jumlah, harga_satuan))
        return cursor.lastrowid

    def pakai_suku(self, nomor, suku_kode, jumlah):
        """Pemakaian baru: pengurangan stok dan rincian disimpan bersama."""
        with self._transaksi():
            wo = self._dikerjakan(nomor)
            barang = self.suku.cari(suku_kode)
            wo.pakai_suku(barang, jumlah)
            self.suku.ubah(barang.kode, barang.nama, barang.harga, barang.stok)
            return self.tambah_suku(wo.id, barang.kode, jumlah, barang.harga)

    def ubah_suku(self, nomor_rincian, suku_kode, jumlah):
        validasi_bilangan(jumlah, "Jumlah barang")
        suku_kode = self._kunci(suku_kode)
        with self._transaksi():
            rincian = self.cari_rincian_suku(nomor_rincian)
            self._dikerjakan(rincian["work_order_id"])
            lama = self.suku.cari(rincian["suku_kode"])
            if lama.kode == suku_kode:
                selisih = jumlah - rincian["jumlah"]
                if selisih > 0:
                    lama.ambil(selisih)
                else:
                    lama.stok -= selisih
                barang = lama
                harga = rincian["harga_satuan"]
            else:
                barang = self.suku.cari(suku_kode)
                barang.ambil(jumlah)
                lama.stok += rincian["jumlah"]
                self.suku.ubah(lama.kode, lama.nama, lama.harga, lama.stok)
                harga = barang.harga
            self.suku.ubah(barang.kode, barang.nama, barang.harga, barang.stok)
            self._sql("UPDATE rincian_suku SET suku_kode = ?, jumlah = ?, harga_satuan = ? WHERE id = ?",
                      (barang.kode, jumlah, harga, rincian["id"]))
            return self.cari_rincian_suku(rincian["id"])

    def hapus_suku(self, nomor_rincian):
        with self._transaksi():
            rincian = self.cari_rincian_suku(nomor_rincian)
            self._dikerjakan(rincian["work_order_id"])
            barang = self.suku.cari(rincian["suku_kode"])
            barang.stok += rincian["jumlah"]
            self.suku.ubah(barang.kode, barang.nama, barang.harga, barang.stok)
            self._sql("DELETE FROM rincian_suku WHERE id = ?", (rincian["id"],))

    @staticmethod
    def _kunci(nilai):
        return validasi_teks(nilai, "Kode atau plat").upper()

    @staticmethod
    def _id(nilai):
        if isinstance(nilai, str):
            nilai = nilai.strip().upper()
            if nilai.startswith("WO"):
                nilai = nilai[2:]
            if not nilai.isascii() or not nilai.isdigit():
                raise DataTidakValidError("Nomor harus berupa angka positif atau WO diikuti angka.")
            try:
                nilai = int(nilai)
            except ValueError as error:
                raise DataTidakValidError("Nomor terlalu panjang.") from error
        validasi_bilangan(nilai, "Nomor")
        if nilai > 9223372036854775807:
            raise DataTidakValidError("Nomor melampaui batas penyimpanan database.")
        return nilai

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
