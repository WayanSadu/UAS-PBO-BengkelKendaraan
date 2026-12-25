
"""menu Rich"""

import sqlite3

from rich.console import Console
from rich.prompt import Prompt, IntPrompt
from rich.table import Table
from rich.text import Text

from exceptions import BengkelError
from services import BengkelService, KOLOM

# daftar nama data untuk judul tampilan
NAMA = {
    "pelanggan": "Pelanggan",
    "kendaraan": "Kendaraan",
    "mekanik": "Mekanik",
    "layanan": "Layanan",
    "suku_cadang": "Suku cadang",
    "work_order": "Catatan servis"
}

# daftar nama class repository untuk setiap jenis data
REPOSITORY = {
    "pelanggan": "PelangganRepository",
    "kendaraan": "KendaraanRepository",
    "mekanik": "MekanikRepository",
    "layanan": "LayananRepository",
    "suku_cadang": "SukuCadangRepository",
    "work_order": "WorkOrderRepository"
}

# Muntuk mengubah angka menjadi format rupiah
def rupiah(nilai):
    return "Rp" + f"{nilai:,}".replace(",", ".")

# class untuk mengatur tampilan dan menu aplikasi
class AplikasiBengkel:
    # untuk menerima service dan menyiapkan konsol
    def __init__(self, service, console=None):
        self.service = service
        self.console = console or Console()

    # untuk meminta teks atau pilihan dari petugas
    def tanya(self, teks, pilihan=None, default=None):
        opsi = {"console": self.console}

        if pilihan is not None:
            opsi["choices"] = pilihan

        if default is not None:
            opsi["default"] = str(default)

        return Prompt.ask(teks, **opsi)

    # untuk meminta input bilangan bulat
    def angka(self, teks, default=None):
        opsi = {"console": self.console}

        if default is not None:
            opsi["default"] = default

        return IntPrompt.ask(teks, **opsi)

    # untuk membuat dan menampilkan tabel dengan Rich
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

    # untuk menampilkan tabel sesuai jenis data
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

    # untuk formulir pengisian data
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

    # Menangani kesalahan agar aplikasi tetap berjalan.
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

    # untuk tampilan menu data atau tampilan tiap tabel
    def menu_data(self, jenis):

        while True:
            self.console.rule("Kelola " + NAMA[jenis])

            try:
                self.tampil(jenis, self.service.semua(jenis))

            except (BengkelError, sqlite3.Error) as error:
                self.console.print(
                    "Gagal menampilkan daftar: " + str(error),
                    style="red",
                    markup=False
                )
                return

            self.console.print(
                "1. Cari detail\n"
                "2. Tambah data\n"
                "3. Ubah data\n"
                "4. Hapus data\n"
                "0. Kembali ke menu utama\n"
            )

            pilihan = Prompt.ask(
                "Pilihan nomor menu",
                choices=["1", "2", "3", "4", "0"],
                show_choices=False,
                console=self.console
            )

            if pilihan == "0":
                return

            self.jalankan_aksi(
                lambda: self.aksi_data(jenis, pilihan)
            )

    # untuk menjalankan CRUD data
    def aksi_data(self, jenis, pilihan):
        method = {
            "1": "cari",
            "2": "tambah",
            "3": "ubah",
            "4": "hapus"
        }[pilihan]

        self.service.pastikan_fitur(jenis, method)

        if pilihan == "1":
            kunci = self.tanya("Kode atau plat")
            objek = self.service.cari(jenis, kunci)
            self.tampil(jenis, [objek])


        elif pilihan == "2":
            objek = self.service.tambah(jenis, self.form(jenis))

            self.console.print(
                "Data berhasil ditambahkan.",
                style="green"
            )

            self.tampil(jenis, [objek])

        elif pilihan == "3":
            kunci = self.tanya("Kode atau plat yang diubah")

            lama = self.service.cari(jenis, kunci)

            objek = self.service.ubah(
                jenis,
                kunci,
                self.form(jenis, lama)
            )

            self.tampil(jenis, [objek])

        elif pilihan == "4":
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

    # untuk tampilan tagihan.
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

    # untuk tampilan detail servis.
    def detail_servis(self, nomor):
        while True:
            wo = self.service.cari("work_order", nomor)

            self.tagihan(wo)

            self.console.print(
                "\n1. Kelola jasa servis\n"
                "2. Kelola suku cadang\n"
                "3. Ubah status\n"
                "4. Hapus catatan servis\n"
                "\n0. Kembali ke daftar servis\n"
            )

            pilihan = Prompt.ask(
                "Pilih nomor menu",
                choices=["1", "2", "3", "4", "0"],
                show_choices=False,
                console=self.console
            )

            if pilihan == "0":
                return

            try:
                if pilihan == "1":
                    self.menu_rincian(wo.id, barang=False)

                elif pilihan == "2":
                    self.menu_rincian(wo.id, barang=True)

                elif pilihan == "3":
                    self.ubah_status_servis(wo.id)

                elif pilihan == "4":
                    if self.hapus_catatan_servis(wo.id):
                        return

            except (BengkelError, sqlite3.Error) as error:
                self.console.print(
                    str(error),
                    style="red",
                    markup=False
                )

    # untuk mengubah status servis.
    def ubah_status_servis(self, nomor):
        wo = self.service.cari("work_order", nomor)
        tujuan = wo.URUTAN_STATUS.get(wo.status)

        self.console.rule("Ubah status " + wo.nomor)
        self.console.print("Status sekarang: " + wo.status.title())

        if tujuan is None:
            self.console.print(
                "Servis sudah dibayar. Tidak ada perubahan status berikutnya."
            )
            return

        nama_tindakan = {
            "dikerjakan": "Mulai pengerjaan",
            "selesai": "Tandai pengerjaan selesai",
            "dibayar": "Catat pembayaran diterima"
        }

        self.console.print(
            "\n1. " + nama_tindakan[tujuan]
            + "\n0. Kembali ke detail servis\n"
        )

        pilihan = Prompt.ask(
            "Pilih nomor menu",
            choices=["1", "0"],
            show_choices=False,
            console=self.console
        )

        if pilihan == "0":
            return

        if tujuan == "dibayar":
            pertanyaan = (
                f"Pembayaran {rupiah(wo.total())} sudah diterima?"
            )
        else:
            pertanyaan = (
                "Ubah status menjadi " + tujuan.title() + "?"
            )

        if self.tanya(pertanyaan, ["y", "t"], "t") != "y":
            self.console.print("Perubahan status dibatalkan.")
            return

        self.service.ubah_status(wo.id, tujuan)

        self.console.print(
            "Status berhasil diubah menjadi " + tujuan.title(),
            style="green"
        )

    # untuk menghapus catatan servis
    def hapus_catatan_servis(self, nomor):
        wo = self.service.cari("work_order", nomor)

        self.console.rule("Hapus servis " + wo.nomor)

        self.console.print(
            f"Pelanggan: {wo.pelanggan.nama}\n"
            f"Kendaraan: {wo.kendaraan.plat_nomor}\n"
            f"Status: {wo.status.title()}",
            markup=False
        )

        if (
            wo.status != "antre"
            or wo.rincian.jasa
            or wo.rincian.suku
        ):
            self.console.print(
                "\nServis tidak dapat dihapus.\n"
                "Penghapusan hanya untuk servis yang masih antre "
                "dan belum mempunyai rincian.\n"
                "\n0. Kembali ke detail servis"
            )

            Prompt.ask(
                "Pilih nomor menu",
                choices=["0"],
                show_choices=False,
                console=self.console
            )

            return False

        self.console.print(
            "\nCatatan servis ini akan dihapus.\n"
            "\n1. Ya, hapus catatan servis\n"
            "0. Batal dan kembali\n"
        )

        pilihan = Prompt.ask(
            "Pilih nomor menu",
            choices=["1", "0"],
            show_choices=False,
            console=self.console
        )

        if pilihan == "0":
            return False

        self.service.hapus_servis(wo.id)
        self.console.print("Catatan servis berhasil dihapus.")

        return True

    # untuk membuat servis baru.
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

        self.detail_servis(wo.id)

    # untuk menjalankan pilihan menu servis.
    def aksi_servis(self, pilihan):
        if pilihan == "1":
            self.buat_servis()

        elif pilihan == "2":
            nomor = self.tanya("Nomor servis yang dibuka")
            self.detail_servis(nomor)

    # untuk memperbaiki data utama catatan servis yang masih antre
    def koreksi_servis(self, nomor):
        lama = self.service.cari("work_order", nomor)

        if lama.status != "antre":
            self.console.print(
                "Koreksi data hanya untuk servis yang masih antre."
            )
            return

        self.tampil("pelanggan", self.service.semua("pelanggan"))

        kode = self.tanya(
            "Kode pelanggan",
            default=lama.pelanggan.kode
        )

        self.tampil(
            "kendaraan",
            self.service.kendaraan_pelanggan(kode)
        )

        plat = self.tanya(
            "Plat kendaraan",
            default=lama.kendaraan.plat_nomor
        )

        self.tampil("mekanik", self.service.semua("mekanik"))

        mekanik = self.tanya(
            "Kode mekanik",
            default=lama.mekanik.kode
        )

        hasil = self.service.ubah_servis(
            nomor, kode, plat, mekanik
        )

        self.tagihan(hasil)

    # untuk tampilan rincian jasa dan barang.
    def menu_rincian(self, nomor, barang=False):
        wo = self.service.cari("work_order", nomor)

        while True:
            if barang:
                rincian = self.service.rincian_suku(nomor)
                judul = "Suku cadang — " + wo.nomor
                kolom = ("ID", "Kode", "Barang", "Jumlah", "Harga")

                baris = [
                    (
                        r["id"],
                        r["suku_kode"],
                        self.service.cari(
                            "suku_cadang", r["suku_kode"]
                        ).nama,
                        r["jumlah"],
                        rupiah(r["harga_satuan"])
                    )
                    for r in rincian
                ]

            else:
                rincian = self.service.rincian_jasa(nomor)
                judul = "Jasa servis — " + wo.nomor
                kolom = ("ID", "Kode", "Layanan", "Tarif")

                baris = [
                    (
                        r["id"],
                        r["layanan_kode"],
                        self.service.cari(
                            "layanan", r["layanan_kode"]
                        ).nama,
                        rupiah(r["tarif"])
                    )
                    for r in rincian
                ]


            self.tabel(judul, kolom, baris)

            self.console.print(
                "\n1. Tambah\n"
                "2. Ubah\n"
                "3. Hapus\n"
                "\n0. Kembali ke detail servis\n"
            )

            pilihan = Prompt.ask(
                "Pilih nomor menu",
                choices=["1", "2", "3", "0"],
                show_choices=False,
                console=self.console
            )

            if pilihan == "0":
                return

            self.jalankan_aksi(
                lambda: self.aksi_rincian(nomor, barang, pilihan)
            )

    # untuk tambah, ubah, dan hapus rincian.
    def aksi_rincian(self, nomor, barang, pilihan):
        jenis = "suku_cadang" if barang else "layanan"

        if pilihan == "1":
            self.tampil(jenis, self.service.semua(jenis))
            kode = self.tanya("Kode yang ditambahkan")

            if barang:
                jumlah = self.angka("Jumlah pemakaian")
                self.service.pakai_suku(nomor, kode, jumlah)

            else:
                self.service.tambah_layanan(nomor, kode)

        elif pilihan == "2":
            nomor_rincian = self.angka("ID rincian dari tabel")

            self.tampil(jenis, self.service.semua(jenis))
            kode = self.tanya("Kode pengganti")

            if barang:
                jumlah = self.angka("Jumlah baru")
                self.service.ubah_suku(
                    nomor, nomor_rincian, kode, jumlah
                )

            else:
                self.service.ubah_jasa(
                    nomor, nomor_rincian, kode
                )

        elif pilihan == "3":
            nomor_rincian = self.angka("ID rincian dari tabel")

            if self.tanya(
                "Hapus rincian ini?", ["y", "t"], "t"
            ) != "y":
                self.console.print("Penghapusan dibatalkan.")
                return

            if barang:
                self.service.hapus_suku(nomor, nomor_rincian)

            else:
                self.service.hapus_jasa(nomor, nomor_rincian)

    # untuk tampilan daftar servis.
    def menu_servis(self):
        while True:
            self.console.rule("Catatan servis")

            try:
                self.tampil(
                    "work_order",
                    self.service.semua("work_order")
                )

            except (BengkelError, sqlite3.Error) as error:
                self.console.print(
                    str(error),
                    style="red",
                    markup=False
                )
                return

            self.console.print(
                "\n1. Buat servis baru\n"
                "2. Buka servis yang sudah ada\n"
                "\n0. Kembali ke menu utama\n"
            )

            pilihan = Prompt.ask(
                "Pilih nomor menu",
                choices=["1", "2", "0"],
                show_choices=False,
                console=self.console
            )

            if pilihan == "0":
                return

            self.jalankan_aksi(
                lambda: self.aksi_servis(pilihan)
            )

    # untuk tampilan menu utama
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

# Ini untuk menyiapkan database dan service.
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

#untuk memulai aplikasi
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

# untuk menjalankan program.
if __name__ == "__main__":
    raise SystemExit(main())
