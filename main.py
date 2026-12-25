
"""Anggota 3: menu Rich untuk aplikasi bengkel."""

import sqlite3

from rich.console import Console
from rich.prompt import Prompt, IntPrompt
from rich.table import Table
from rich.text import Text

from exceptions import BengkelError
from services import BengkelService, KOLOM


NAMA = {
    "pelanggan": "Pelanggan",
    "kendaraan": "Kendaraan",
    "mekanik": "Mekanik",
    "layanan": "Layanan",
    "suku_cadang": "Suku cadang",
    "work_order": "Catatan servis"
}

REPOSITORY = {
    "pelanggan": "PelangganRepository",
    "kendaraan": "KendaraanRepository",
    "mekanik": "MekanikRepository",
    "layanan": "LayananRepository",
    "suku_cadang": "SukuCadangRepository",
    "work_order": "WorkOrderRepository"
}


def rupiah(nilai):
    return "Rp" + f"{nilai:,}".replace(",", ".")


class AplikasiBengkel:
    def __init__(self, service, console=None):
        self.service = service
        self.console = console or Console()

    def tanya(self, teks, pilihan=None, default=None):
        opsi = {"console": self.console}

        if pilihan is not None:
            opsi["choices"] = pilihan

        if default is not None:
            opsi["default"] = str(default)

        return Prompt.ask(teks, **opsi)

    def angka(self, teks, default=None):
        opsi = {"console": self.console}

        if default is not None:
            opsi["default"] = default

        return IntPrompt.ask(teks, **opsi)

    def tabel(self, judul, kolom, baris):
        tabel = Table(title=judul, header_style="bold cyan")

        for nama in kolom:
            tabel.add_column(nama.replace("_", " ").title())

        ada = False

        for isi in baris:
            ada = True
            tabel.add_row(*(Text(str(nilai)) for nilai in isi))

        self.console.print(tabel)

        if not ada:
            self.console.print("Belum ada data yang ditampilkan.")

    def tampil(self, jenis, objek):
        if jenis == "work_order":
            self.tabel(
                NAMA[jenis],
                ("nomor", "pelanggan", "kendaraan", "status", "total"),
                (
                    (
                        o.nomor,
                        o.pelanggan.nama,
                        o.kendaraan.plat_nomor,
                        o.status,
                        rupiah(o.total())
                    )
                    for o in objek
                )
            )
        else:
            kolom = KOLOM[jenis]

            self.tabel(
                NAMA[jenis],
                kolom,
                (
                    tuple(
                        ("Ya" if o.member else "Tidak")
                        if k == "member"
                        else getattr(o, k)
                        for k in kolom
                    )
                    for o in objek
                )
            )

    def form(self, jenis, lama=None):
        data = {}

        for kolom in KOLOM[jenis]:
            nilai_lama = (
                getattr(lama, kolom)
                if lama is not None
                else None
            )

            if lama is not None and kolom == KOLOM[jenis][0]:
                data[kolom] = nilai_lama

            elif kolom == "member":
                default = "y" if nilai_lama else "t"

                data[kolom] = (
                    self.tanya(
                        "Member? y = ya, t = tidak",
                        ["y", "t"],
                        default
                    ) == "y"
                )

            elif kolom == "jenis":
                data[kolom] = self.tanya(
                    "Jenis kendaraan",
                    ["motor", "mobil"],
                    nilai_lama
                )

            elif kolom in ("stok", "harga", "tarif_dasar"):
                data[kolom] = self.angka(
                    kolom.replace("_", " ").title(),
                    nilai_lama
                )

            else:
                data[kolom] = self.tanya(
                    kolom.replace("_", " ").title(),
                    default=nilai_lama
                )

        return data
    
    def jalankan_aksi(self, aksi):
        """Menangani kesalahan agar menu tetap berjalan."""
        try:
            aksi()

        except BengkelError as error:
            self.console.print(
                str(error),
                style="red",
                markup=False
            )

        except sqlite3.IntegrityError:
            self.console.print(
                "Data ditolak: identitas ganda, data masih dipakai, "
                "atau nilai tidak sesuai aturan.",
                style="red"
            )

        except sqlite3.Error:
            self.console.print(
                "Penyimpanan gagal. Periksa akses database dan coba kembali.",
                style="red"
            )

        else:
            self.console.print(
                "Proses selesai.",
                style="green"
            )

    def menu_data(self, jenis):
        while True:
            self.console.rule("Kelola " + NAMA[jenis])

            self.console.print(
                "1. Daftar  2. Cari detail  3. Tambah  "
                "4. Ubah  5. Hapus  0. Kembali"
            )

            pilihan = self.tanya(
                "Pilihan",
                ["1", "2", "3", "4", "5", "0"]
            )

            if pilihan == "0":
                return

            self.jalankan_aksi(
                lambda: self.aksi_data(jenis, pilihan)
            )

    def aksi_data(self, jenis, pilihan):
        method = {
            "1": "semua",
            "2": "cari",
            "3": "tambah",
            "4": "ubah",
            "5": "hapus"
        }[pilihan]

        self.service.pastikan_fitur(jenis, method)

        if pilihan == "1":
            self.tampil(
                jenis,
                self.service.semua(jenis)
            )

        elif pilihan == "2":
            self.tampil(
                jenis,
                [
                    self.service.cari(
                        jenis,
                        self.tanya("Kode atau plat")
                    )
                ]
            )

        elif pilihan == "3":
            objek = self.service.tambah(
                jenis,
                self.form(jenis)
            )

            self.console.print(
                "Data berhasil ditambahkan.",
                style="green"
            )

            self.tampil(jenis, [objek])

        elif pilihan == "4":
            kunci = self.tanya("Kode atau plat yang diubah")

            lama = self.service.cari(jenis, kunci)

            objek = self.service.ubah(
                jenis,
                kunci,
                self.form(jenis, lama)
            )

            self.tampil(jenis, [objek])

        else:
            kunci = self.tanya("Kode atau plat yang dihapus")

            self.tampil(
                jenis,
                [self.service.cari(jenis, kunci)]
            )

            if self.tanya(
                "Hapus data ini?",
                ["y", "t"],
                "t"
            ) == "y":

                self.service.hapus(jenis, kunci)

                self.console.print("Data dihapus.")

            else:
                self.console.print("Penghapusan dibatalkan.")

    def tagihan(self, wo):
        self.console.rule("Rincian " + wo.nomor)

        self.console.print(
            f"Pelanggan: {wo.pelanggan.nama} | "
            f"Kendaraan: {wo.kendaraan} | "
            f"Mekanik: {wo.mekanik.nama}",
            markup=False
        )

        self.console.print(f"Status: {wo.status}")

        self.tabel(
            "Jasa",
            ("kode", "layanan", "tarif"),
            (
                (l.kode, l.nama, rupiah(t))
                for l, t in wo.rincian.jasa
            )
        )

        self.tabel(
            "Pemakaian barang",
            ("kode", "barang", "jumlah", "harga", "subtotal"),
            (
                (s.kode, s.nama, j, rupiah(h), rupiah(j*h))
                for s, j, h in wo.rincian.suku
            )
        )

        jasa = wo.rincian.subtotal_jasa()

        self.console.print(f"Jasa: {rupiah(jasa)}")

        self.console.print(
            f"Diskon jasa: "
            f"{rupiah(wo.hitung_diskon(jasa, wo.member_saat_transaksi))}"
        )

        self.console.print(
            f"Barang: {rupiah(wo.rincian.subtotal_suku())}"
        )

        self.console.print(
            "Total: " + rupiah(wo.total()),
            style="bold green"
        )

    def buat_servis(self):
        self.service.pastikan_fitur("work_order", "tambah")

        while True:
            nama = self.tanya("Cari nama pelanggan")
            hasil = self.service.cari_pelanggan(nama)

            self.tabel(
                "Hasil pencarian pelanggan",
                ("kode", "nama", "kendaraan"),
                (
                    (
                        p.kode,
                        p.nama,
                        ", ".join(
                            k.plat_nomor
                            for k in self.service.kendaraan_pelanggan(p.kode)
                        ) or "Belum terdaftar"
                    )
                    for p in hasil
                )
            )

            if hasil:
                kode = self.tanya(
                    "Pilih kode pelanggan dari hasil pencarian"
                ).strip().upper()

                if kode in [p.kode for p in hasil]:
                    break

            self.console.print(
                "Pelanggan belum dipilih. Pilih dari hasil pencarian "
                "atau kembali untuk mendaftarkan pelanggan."
            )

            if self.tanya(
                "Ulangi pencarian?",
                ["y", "t"],
                "t"
            ) == "t":
                return

        kendaraan = self.service.kendaraan_pelanggan(kode)

        while True:
            self.tampil("kendaraan", kendaraan)

            if self.tanya(
                "Tambahkan kendaraan lain untuk pelanggan ini?",
                ["y", "t"],
                "t"
            ) == "t":
                break

            data = {
                "plat_nomor": self.tanya("Plat nomor"),
                "merek": self.tanya("Merek"),
                "jenis": self.tanya("Jenis", ["motor", "mobil"]),
                "pelanggan_kode": kode
            }

            self.service.tambah("kendaraan", data)

            kendaraan = self.service.kendaraan_pelanggan(kode)

        if not kendaraan:
            self.console.print(
                "Daftarkan kendaraan pelanggan sebelum membuat catatan servis."
            )
            return

        plat = self.tanya("Plat kendaraan yang dibawa")

        self.tampil(
            "mekanik",
            self.service.semua("mekanik")
        )

        wo = self.service.buat_servis(
            kode,
            plat,
            self.tanya("Kode mekanik")
        )

        self.tagihan(wo)

    def aksi_servis(self, pilihan):
        if pilihan == "1":
            self.tampil(
                "work_order",
                self.service.semua("work_order")
            )

        elif pilihan == "3":
            self.buat_servis()

        else:
            nomor = self.tanya(
                "Nomor catatan servis, contoh WO0001"
            )

            if pilihan == "2":
                self.tagihan(
                    self.service.cari("work_order", nomor)
                )

            elif pilihan == "4":
                tujuan = self.tanya(
                    "Status tujuan",
                    ["dikerjakan", "selesai", "dibayar"]
                )

                self.tagihan(
                    self.service.ubah_status(nomor, tujuan)
                )

            elif pilihan == "5":
                self.tampil(
                    "layanan",
                    self.service.semua("layanan")
                )

                self.tagihan(
                    self.service.tambah_layanan(
                        nomor,
                        self.tanya("Kode layanan")
                    )
                )

            elif pilihan == "6":
                self.tampil(
                    "suku_cadang",
                    self.service.semua("suku_cadang")
                )

                kode = self.tanya("Kode suku cadang")

                self.tagihan(
                    self.service.pakai_suku(
                        nomor,
                        kode,
                        self.angka("Jumlah pemakaian")
                    )
                )

            else:
                self.tagihan(
                    self.service.cari("work_order", nomor)
                )

                if self.tanya(
                    "Hapus catatan antre ini?",
                    ["y", "t"],
                    "t"
                ) == "y":
                    self.service.hapus_servis(nomor)
                    self.console.print("Catatan servis dihapus.")

    def menu_servis(self):
        while True:
            self.console.rule("Catatan servis")

            self.console.print(
                "1. Daftar  2. Detail/tagihan  3. Buat baru  "
                "4. Ubah status\n"
                "5. Tambah layanan  6. Pakai barang  "
                "7. Hapus antre  0. Kembali"
            )

            pilihan = self.tanya(
                "Pilihan",
                [str(i) for i in range(8)]
            )

            if pilihan == "0":
                return

            self.jalankan_aksi(
                lambda: self.aksi_servis(pilihan)
            )

    def jalankan(self):
        try:
            while True:
                self.console.rule("BENGKEL SERVIS KENDARAAN")

                self.console.print(
                    "1. Pelanggan\n"
                    "2. Kendaraan\n"
                    "3. Mekanik\n"
                    "4. Layanan\n"
                    "5. Suku cadang\n"
                    "6. Catatan servis dan tagihan\n"
                    "0. Keluar"
                )

                pilihan = self.tanya(
                    "Pilihan",
                    [str(i) for i in range(7)]
                )

                if pilihan == "0":
                    break

                if pilihan == "6":
                    self.menu_servis()

                else:
                    jenis = (
                        "pelanggan",
                        "kendaraan",
                        "mekanik",
                        "layanan",
                        "suku_cadang"
                    )[int(pilihan) - 1]

                    self.menu_data(jenis)

        except (KeyboardInterrupt, EOFError):
            self.console.print("\nInput diakhiri.")

        finally:
            self.service.tutup()
            self.console.print(
                "Aplikasi ditutup. Koneksi database ditutup."
            )

def buat_service():
    # Import ditunda agar class tampilan dapat diuji.
    from database import Database
    import repositories

    db = Database()

    try:
        siapkan = getattr(db, "buat_tabel", None)

        if callable(siapkan):
            siapkan()
        else:
            db.buat_tabel_pelanggan()

        repo = {}

        for jenis, nama in REPOSITORY.items():
            cls = getattr(repositories, nama, None)

            if cls is not None:
                repo[jenis] = cls(db)

        return BengkelService(db, repo)

    except BaseException:
        db.tutup()
        raise


def main():
    console = Console()

    try:
        service = buat_service()

    except (BengkelError, sqlite3.Error, OSError):
        console.print(
            "Aplikasi gagal dibuka. Periksa persiapan database.",
            style="red"
        )
        return 1

    AplikasiBengkel(service, console).jalankan()

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
