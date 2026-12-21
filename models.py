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