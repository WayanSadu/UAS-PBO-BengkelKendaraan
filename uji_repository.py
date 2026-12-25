"""Menu pengujian anggota 2. Aplikasi utama kelompok tetap main.py."""

import sqlite3

from database import Database
from exceptions import BengkelError, DataTidakValidError
from models import Pelanggan, Mekanik, Motor, Mobil, Layanan, SukuCadang, WorkOrder
from repositories import (
    PelangganRepository, MekanikRepository,
    KendaraanRepository, LayananRepository, SukuCadangRepository, WorkOrderRepository,
)


FIELD = {
    "pelanggan": (("kode", str), ("nama", str), ("member", bool)),
    "mekanik": (("kode", str), ("nama", str)),
    "kendaraan": (("plat_nomor", str), ("merek", str), ("jenis", str), ("pelanggan_kode", str)),
    "layanan": (("kode", str), ("nama", str), ("tarif_dasar", int)),
    "suku_cadang": (("kode", str), ("nama", str), ("harga", int), ("stok", int)),
}


def _uang(nilai):
    return "Rp" + f"{nilai:,}".replace(",", ".")


def _pilihan(judul, daftar):
    print("\n=== " + judul.upper() + " ===")
    for nomor, nama in enumerate(daftar, 1):
        print(f"{nomor}. {nama}")
    print("0. Kembali / keluar")
    return input("Pilihan: ").strip()


def _aksi(fungsi):
    try:
        fungsi()
    except (BengkelError, sqlite3.Error, ValueError) as error:
        print(f"Proses ditolak: {error}")


def _form(jenis, lama=None):
    data = {}
    for nomor, (kolom, tipe) in enumerate(FIELD[jenis]):
        nilai_lama = getattr(lama, kolom) if lama is not None else None
        if nomor == 0 and lama is not None:
            data[kolom] = nilai_lama
            continue
        label = kolom.replace("_", " ").title()
        if tipe is bool:
            label += " (y/t)"
        elif kolom == "jenis":
            label += " (motor/mobil)"
        if nilai_lama is not None:
            label += f" [{nilai_lama}]"
        teks = input(label + ": ").strip()
        if not teks and nilai_lama is not None:
            data[kolom] = nilai_lama
        elif tipe is int:
            try:
                data[kolom] = int(teks)
            except ValueError:
                raise DataTidakValidError(label + " harus bilangan bulat.")
        elif tipe is bool:
            if teks.lower() not in ("y", "t"):
                raise DataTidakValidError("Status member diisi y atau t.")
            data[kolom] = teks.lower() == "y"
        else:
            data[kolom] = teks
    if jenis == "kendaraan":
        jenis_kendaraan = data["jenis"].lower()
        if jenis_kendaraan not in ("motor", "mobil"):
            raise DataTidakValidError("Jenis kendaraan harus motor atau mobil.")
        cls = Motor if jenis_kendaraan == "motor" else Mobil
        objek = cls(data["plat_nomor"], data["merek"], data["pelanggan_kode"])
    else:
        cls = {"pelanggan": Pelanggan, "mekanik": Mekanik, "layanan": Layanan,
               "suku_cadang": SukuCadang}[jenis]
        objek = cls(**data)
    return tuple(getattr(objek, kolom) for kolom, _ in FIELD[jenis])


def _tampil(jenis, daftar):
    if not daftar:
        print("Belum ada data.")
        return
    print(" | ".join(k.upper() for k, _ in FIELD[jenis]))
    for objek in daftar:
        print(" | ".join(str(getattr(objek, k)) for k, _ in FIELD[jenis]))


def _konfirmasi():
    return input("Yakin hapus data ini? (y/t): ").strip().lower() == "y"


def _aksi_master(jenis, repo, pilihan):
    if pilihan == "1":
        repo.tambah(*_form(jenis))
        print("Data berhasil ditambahkan.")
    elif pilihan == "2":
        _tampil(jenis, repo.semua())
    elif pilihan == "3":
        kode = input("Kode / plat: ").strip().upper()
        _tampil(jenis, [repo.cari(kode)])
    elif pilihan == "4":
        kode = input("Kode / plat yang diubah: ").strip().upper()
        lama = repo.cari(kode)
        _tampil(jenis, [lama])
        repo.ubah(*_form(jenis, lama))
        print("Data berhasil diubah.")
    elif pilihan == "5":
        kode = input("Kode / plat yang dihapus: ").strip().upper()
        _tampil(jenis, [repo.cari(kode)])
        if _konfirmasi():
            repo.hapus(kode)
            print("Data berhasil dihapus.")
        else:
            print("Penghapusan dibatalkan.")
    else:
        print("Pilihan tidak tersedia.")


def _menu_master(jenis, repo):
    while True:
        pilihan = _pilihan(jenis.replace("_", " "), ["Tambah", "Daftar", "Cari", "Ubah", "Hapus"])
        if pilihan == "0":
            return
        _aksi(lambda: _aksi_master(jenis, repo, pilihan))


def _tagihan(wo):
    print(f"\n{wo.nomor} | {wo.pelanggan.nama} | {wo.kendaraan} | {wo.mekanik.nama} | {wo.status}")
    for layanan, tarif in wo.rincian.jasa:
        print(f"Jasa: {layanan.kode} - {layanan.nama}: {_uang(tarif)}")
    for barang, jumlah, harga in wo.rincian.suku:
        print(f"Barang: {barang.kode} - {barang.nama}: {jumlah} x {_uang(harga)}")
    jasa = wo.rincian.subtotal_jasa()
    print("Subtotal jasa:", _uang(jasa))
    print("Diskon jasa:", _uang(wo.hitung_diskon(jasa, wo.member_saat_transaksi)))
    print("Subtotal barang:", _uang(wo.rincian.subtotal_suku()))
    print("TOTAL:", _uang(wo.total()))


def _aksi_servis(repo, pilihan):
    if pilihan in ("1", "4"):
        nomor = input("Nomor servis yang dikoreksi: ") if pilihan == "4" else None
        pelanggan = input("Kode pelanggan: ").strip().upper()
        plat = input("Plat kendaraan: ")
        mekanik = input("Kode mekanik: ").strip().upper()
        if pilihan == "1":
            wo = WorkOrder(repo.pelanggan.cari(pelanggan), repo.kendaraan.cari(plat), repo.mekanik.cari(mekanik))
            _tagihan(repo.tambah(wo))
        else:
            _tagihan(repo.ubah(nomor, pelanggan, plat, mekanik))
    elif pilihan == "2":
        daftar = repo.semua()
        if not daftar:
            print("Belum ada servis.")
        for wo in daftar:
            print(f"{wo.nomor} | {wo.pelanggan.nama} | {wo.kendaraan} | {wo.status} | {_uang(wo.total())}")
    elif pilihan == "3":
        _tagihan(repo.cari(input("Nomor servis: ")))
    elif pilihan == "5":
        nomor = input("Nomor servis: ")
        status = input("Status tujuan (dikerjakan/selesai/dibayar): ")
        _tagihan(repo.ubah_status(nomor, status))
    elif pilihan == "6":
        nomor = input("Nomor servis yang dihapus: ")
        _tagihan(repo.cari(nomor))
        if _konfirmasi():
            repo.hapus(nomor)
            print("Servis dihapus.")
        else:
            print("Penghapusan dibatalkan.")
    else:
        print("Pilihan tidak tersedia.")


def _tampil_rincian(rows):
    if not rows:
        print("Belum ada rincian.")
    for row in rows:
        print(" | ".join(f"{k}: {v}" for k, v in row.items()))


def _aksi_rincian(repo, barang, pilihan):
    if pilihan == "1":
        nomor = input("Nomor servis: ")
        kode = input("Kode barang: " if barang else "Kode layanan: ")
        if barang:
            nomor_rincian = repo.pakai_suku(nomor, kode, int(input("Jumlah: ")))
        else:
            nomor_rincian = repo.tambah_jasa(nomor, kode)
        print("Rincian ditambahkan. ID rincian:", nomor_rincian)
    elif pilihan == "2":
        nomor = input("Nomor servis: ")
        _tampil_rincian(repo.rincian_suku(nomor) if barang else repo.rincian_jasa(nomor))
    elif pilihan == "3":
        nomor = input("ID rincian: ")
        row = repo.cari_rincian_suku(nomor) if barang else repo.cari_rincian_jasa(nomor)
        _tampil_rincian([row])
    elif pilihan == "4":
        nomor = input("ID rincian yang diubah: ")
        kode = input("Kode barang: " if barang else "Kode layanan: ")
        row = repo.ubah_suku(nomor, kode, int(input("Jumlah baru: "))) if barang else repo.ubah_jasa(nomor, kode)
        _tampil_rincian([row])
    elif pilihan == "5":
        nomor = input("ID rincian yang dihapus: ")
        row = repo.cari_rincian_suku(nomor) if barang else repo.cari_rincian_jasa(nomor)
        _tampil_rincian([row])
        if _konfirmasi():
            if barang:
                repo.hapus_suku(nomor)
            else:
                repo.hapus_jasa(nomor)
            print("Rincian dihapus. Stok barang, jika ada, telah dikembalikan.")
        else:
            print("Penghapusan dibatalkan.")
    else:
        print("Pilihan tidak tersedia.")


def main():
    db = None
    try:
        db = Database()
        db.buat_tabel()
        master = [("pelanggan", PelangganRepository(db)), ("mekanik", MekanikRepository(db)),
                  ("kendaraan", KendaraanRepository(db)), ("layanan", LayananRepository(db)),
                  ("suku_cadang", SukuCadangRepository(db))]
        wo = WorkOrderRepository(db)
        while True:
            pilihan = _pilihan("Uji seluruh CRUD", ["Pelanggan", "Mekanik", "Kendaraan", "Layanan",
                                                               "Suku cadang", "Catatan servis", "Rincian jasa", "Rincian suku cadang"])
            if pilihan == "0":
                break
            if pilihan in ("1", "2", "3", "4", "5"):
                jenis, repo = master[int(pilihan)-1]
                _menu_master(jenis, repo)
            elif pilihan == "6":
                while True:
                    p = _pilihan("Catatan servis", ["Tambah", "Daftar", "Cari/tagihan", "Ubah data antre", "Ubah status", "Hapus antre"])
                    if p == "0":
                        break
                    _aksi(lambda: _aksi_servis(wo, p))
            elif pilihan in ("7", "8"):
                while True:
                    p = _pilihan("Rincian " + ("jasa" if pilihan == "7" else "barang"), ["Tambah", "Daftar per servis", "Cari ID rincian", "Ubah", "Hapus"])
                    if p == "0":
                        break
                    _aksi(lambda: _aksi_rincian(wo, pilihan == "8", p))
            else:
                print("Pilihan tidak tersedia.")
    except (BengkelError, sqlite3.Error, OSError) as error:
        print(f"Gagal menyiapkan uji CRUD: {error}")
        return 1
    except (EOFError, KeyboardInterrupt):
        print("\nPercobaan diakhiri.")
    finally:
        if db is not None:
            db.tutup()
        print("Koneksi ditutup.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
