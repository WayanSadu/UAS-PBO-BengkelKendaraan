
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