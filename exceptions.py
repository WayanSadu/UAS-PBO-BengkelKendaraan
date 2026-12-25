"""Hierarki exception aplikasi; melanjutkan proyek UTS."""


class BengkelError(Exception):
    """Induk seluruh kesalahan yang dapat ditangani oleh menu aplikasi."""


class DataTidakValidError(BengkelError):
    """Format atau nilai data tidak sesuai."""


class AturanBisnisError(BengkelError):
    """Operasi melanggar aturan bengkel."""


class StokTidakCukupError(AturanBisnisError):
    """Permintaan suku cadang melebihi persediaan."""


class DataTidakDitemukanError(BengkelError):
    """Kode atau nomor yang dicari tidak terdaftar."""


class PenyimpananError(BengkelError):
    """Database gagal diakses atau disimpan."""
