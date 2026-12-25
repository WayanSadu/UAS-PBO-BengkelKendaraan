# Aplikasi Bengkel Servis Kendaraan

Proyek UAS Pemrograman Berorientasi Objek menggunakan Python, SQLite, dan Rich.
Proyek ini melanjutkan aplikasi bengkel pada tugas UTS, termasuk validasi data
dan hierarki custom exception yang dikembangkan untuk kebutuhan penyimpanan.

## 1. Deskripsi aplikasi dan studi kasus

Aplikasi membantu petugas bengkel mengelola pelanggan, kendaraan, mekanik,
layanan, persediaan suku cadang, serta catatan servis dan tagihan. Data disimpan
dalam SQLite agar tetap tersedia setelah program ditutup dan dibuka kembali.

Contoh alur penggunaan: pelanggan baru didaftarkan beserta kendaraannya.
Untuk kunjungan berikutnya, petugas memilih pelanggan dan kendaraan yang sesuai,
kemudian membuat catatan servis, menentukan mekanik, menambahkan jasa dan suku
cadang, serta menyelesaikan proses sampai pembayaran. Satu pelanggan dapat
mempunyai lebih dari satu kendaraan dan melakukan servis berkali-kali.



### Teknologi dan struktur proyek

| Teknologi | Kegunaan |
|---|---|
| Python 3 | Bahasa pemrograman dan penerapan OOP. |
| SQLite melalui modul `sqlite3` | Penyimpanan data lokal dan transaksi. |
| Rich | Menampilkan menu, formulir input, dan tabel pada terminal. |
| Git dan GitHub | Branch anggota, riwayat commit, pull request, dan integrasi. |
| DB Browser for SQLite, opsional | Membantu pengembang memeriksa isi database. |

```text
UAS-PBO-BengkelKendaraan/
├── main.py
├── models.py
├── exceptions.py
├── database.py
├── services.py
├── uji_repository.py
├── requirements.txt
├── README.md
├── .gitignore
├── repositories/
│   ├── __init__.py
│   ├── pelanggan_repository.py
│   ├── kendaraan_repository.py
│   ├── mekanik_repository.py
│   ├── layanan_repository.py
│   ├── suku_cadang_repository.py
│   └── work_order_repository.py
├── doc/
│   ├── class-diagram-bengkel.png
│   └── screenshots/
│       ├── menu-utama.jpeg
│       ├── data-master.jpeg
│       ├── catatan-servis.jpeg
│       ├── pemakaian-suku.jpeg
│       ├── tagihan.jpeg
│       └── penanganan-kesalahan.jpeg
└── data/
    └── bengkel.db
```

Folder `doc/screenshots/` menyimpan tangkapan layar aplikasi.
Folder `data/` dan file `bengkel.db` dibuat otomatis saat aplikasi dijalankan.
File database diabaikan oleh Git sehingga setiap komputer memiliki data lokal
masing-masing.

`models.py` mengatur objek dan validasinya. Folder `repositories/` berisi
operasi penyimpanan dan pembacaan database. `services.py` mengatur proses
aplikasi. `main.py` menampilkan menu utama dan menerima input petugas.
`uji_repository.py` digunakan untuk mencoba operasi CRUD selama pengembangan.

## 2. Daftar class, tanggung jawab, dan hubungan

### Class domain dalam `models.py`

| Class | Tanggung jawab dan hubungan |
|---|---|
| `DataBerkode` | Menyimpan kode dan nama, serta menjadi induk empat class data master. |
| `Pelanggan` | Mewarisi `DataBerkode` dan menyimpan status member. |
| `Mekanik` | Mewarisi kode dan nama dari `DataBerkode`. |
| `Layanan` | Mewarisi `DataBerkode` dan memvalidasi tarif dasar jasa. |
| `SukuCadang` | Mewarisi `DataBerkode`, menyimpan harga/stok, dan menolak pengambilan melebihi stok. |
| `Kendaraan` | Abstract class kendaraan dengan property identitas, merek, pemilik, dan method abstrak `tarif_jasa`. |
| `Motor` | Turunan `Kendaraan`; tarif jasanya satu kali tarif dasar. |
| `Mobil` | Turunan `Kendaraan`; tarif jasanya dua kali tarif dasar. |
| `DiskonJasaMixin` | Menyediakan perhitungan diskon member 10% atas subtotal jasa. |
| `RincianWorkOrder` | Menyimpan daftar jasa dan barang beserta nilai transaksi yang digunakan. |
| `WorkOrder` | Menghubungkan pelanggan, kendaraan, dan mekanik; memiliki objek rincian, mengatur status, dan menghitung total. Mewarisi `DiskonJasaMixin`. |

### Class penyimpanan, service, dan tampilan

| Class | File | Tanggung jawab |
|---|---|---|
| `Database` | `database.py` | Membuka koneksi SQLite, mengaktifkan foreign key, membuat tabel, mengatur transaksi, dan menutup koneksi. |
| `PelangganRepository` | `repositories/pelanggan_repository.py` | CRUD tabel pelanggan; hasil pembacaan berupa objek `Pelanggan`. |
| `KendaraanRepository` | `repositories/kendaraan_repository.py` | CRUD kendaraan; hasil pembacaan berupa `Motor` atau `Mobil`. |
| `MekanikRepository` | `repositories/mekanik_repository.py` | CRUD mekanik; hasil pembacaan berupa objek `Mekanik`. |
| `LayananRepository` | `repositories/layanan_repository.py` | CRUD daftar layanan dan tarif dasarnya. |
| `SukuCadangRepository` | `repositories/suku_cadang_repository.py` | CRUD suku cadang, harga, dan stok. |
| `WorkOrderRepository` | `repositories/work_order_repository.py` | Mengelola catatan servis dan kedua tabel rincian; memulihkan objek `WorkOrder` dari database. Menggunakan lima repository master. |
| `BengkelService` | `services.py` | Menghubungkan proses aplikasi dengan model, repository, dan transaksi database. |
| `AplikasiBengkel` | `main.py` | Menampilkan menu utama, pengelola data, catatan servis, rincian jasa, pemakaian suku cadang, dan tagihan melalui Rich. |

Semua repository dalam satu proses menggunakan koneksi database yang sama.
Pada alur service, penyimpanan stok dan rincian suku cadang berada dalam satu
transaksi agar keduanya berhasil bersama atau dibatalkan bersama.

### Penerapan empat pilar OOP

| Konsep | Contoh pada kode |
|---|---|
| Encapsulation | Atribut private seperti `__kode`, `__nama`, `__stok`, dan `__status`; akses melalui `@property`, validasi saat mengisi data melalui property setter, serta perubahan status melalui method. |
| Inheritance | `Pelanggan`, `Mekanik`, `Layanan`, dan `SukuCadang` mewarisi `DataBerkode`; `Motor`/`Mobil` mewarisi `Kendaraan`. |
| Polymorphism melalui overriding | Pemanggilan `tarif_jasa(layanan)` menghasilkan tarif berbeda sesuai objek `Motor` atau `Mobil`. |
| Abstraksi | `Kendaraan(ABC)` mendeklarasikan `tarif_jasa` dengan `@abstractmethod`; turunannya wajib mengimplementasikan method tersebut. |

### Custom exception

| Class exception | Induk | Kegunaan |
|---|---|---|
| `BengkelError` | `Exception` | Induk kesalahan khusus aplikasi. |
| `DataTidakValidError` | `BengkelError` | Nilai atau format data tidak sesuai. |
| `AturanBisnisError` | `BengkelError` | Operasi melanggar aturan bengkel. |
| `StokTidakCukupError` | `AturanBisnisError` | Permintaan barang melebihi stok. |
| `DataTidakDitemukanError` | `BengkelError` | Identitas data tidak ditemukan. |
| `PenyimpananError` | `BengkelError` | Akses atau penyimpanan database gagal. |
| `FiturBelumSiapError` | `BengkelError` | Repository atau method yang diperlukan service belum tersedia. |

Enam class pertama berada di `exceptions.py`. `FiturBelumSiapError` berada di
`services.py`. Model memakai `raise` saat data atau aturan tidak sesuai.
Program utama menangkap exception dan menampilkan pesan kesalahan.
Blok `else` menampilkan pesan ketika operasi berhasil, sedangkan `finally`
menutup koneksi database ketika aplikasi berakhir.

### Diagram kelas

Diagram ini menampilkan **sembilan class utama beserta atribut utamanya**.
`DataBerkode` ikut ditampilkan agar kode dan nama yang diwarisi oleh pelanggan,
mekanik, layanan, serta suku cadang terlihat jelas.

![Diagram Kelas Bengkel](doc/class-diagram-bengkel.png)

`DataBerkode` menjadi induk pelanggan, mekanik, layanan, dan suku cadang.
`Motor` dan `Mobil` mewarisi `Kendaraan` dengan perhitungan tarif berbeda.
`WorkOrder` menghubungkan pelanggan, kendaraan, mekanik, dan rincian servis.
Tanda `-` berarti private, `+` berarti publik, panah segitiga menunjukkan
pewarisan, dan panah lainnya menunjukkan hubungan penggunaan objek.

## 3. Struktur basis data

Database berada di `data/bengkel.db`. Folder dan file dibuat otomatis ketika
objek `Database` digunakan; struktur tabel disiapkan oleh `buat_tabel()`.
Satu database berisi delapan tabel aplikasi berikut.

PK berarti kunci utama. FK berarti referensi ke tabel lain. Seluruh kolom pada
tabel aplikasi diwajibkan terisi sesuai skema. ID catatan dan rincian dibuat
otomatis menggunakan `INTEGER PRIMARY KEY AUTOINCREMENT`.

| Tabel | Kolom, tipe, dan aturan utama |
|---|---|
| `pelanggan` | `kode TEXT` PK; `nama TEXT`; `member INTEGER` bernilai 0 atau 1, default 0. |
| `kendaraan` | `plat_nomor TEXT` PK; `merek TEXT`; `jenis TEXT` bernilai `motor` atau `mobil`; `pelanggan_kode TEXT` FK ke `pelanggan.kode`. |
| `mekanik` | `kode TEXT` PK; `nama TEXT`. |
| `layanan` | `kode TEXT` PK; `nama TEXT`; `tarif_dasar INTEGER` lebih besar dari 0. |
| `suku_cadang` | `kode TEXT` PK; `nama TEXT`; `harga INTEGER` lebih besar dari 0; `stok INTEGER` minimal 0, default 0. |
| `work_order` | `id INTEGER` PK otomatis; `pelanggan_kode TEXT` FK; `kendaraan_plat TEXT` FK; `mekanik_kode TEXT` FK; `status TEXT` dengan default `antre`; `member_saat_transaksi INTEGER` bernilai 0 atau 1. |
| `rincian_jasa` | `id INTEGER` PK otomatis; `work_order_id INTEGER` FK; `layanan_kode TEXT` FK; `tarif INTEGER` lebih besar dari 0. |
| `rincian_suku` | `id INTEGER` PK otomatis; `work_order_id INTEGER` FK; `suku_kode TEXT` FK; `jumlah INTEGER` lebih besar dari 0; `harga_satuan INTEGER` lebih besar dari 0. |

### Hubungan antar tabel

| Kolom referensi | Mengacu ke | Aturan penghapusan |
|---|---|---|
| `kendaraan.pelanggan_kode` | `pelanggan.kode` | `RESTRICT` |
| `work_order.pelanggan_kode` | `pelanggan.kode` | `RESTRICT` |
| `work_order.kendaraan_plat` | `kendaraan.plat_nomor` | `RESTRICT` |
| `work_order.mekanik_kode` | `mekanik.kode` | `RESTRICT` |
| `rincian_jasa.work_order_id` | `work_order.id` | `CASCADE` |
| `rincian_jasa.layanan_kode` | `layanan.kode` | `RESTRICT` |
| `rincian_suku.work_order_id` | `work_order.id` | `CASCADE` |
| `rincian_suku.suku_kode` | `suku_cadang.kode` | `RESTRICT` |

`RESTRICT` menolak penghapusan data yang masih dirujuk. `CASCADE` pada hubungan
rincian berarti rincian mengikuti penghapusan induknya di tingkat database.
Pada tingkat aplikasi, penghapusan servis tetap dibatasi hanya untuk status
antre tanpa rincian. SQLite juga dapat menampilkan tabel internal
`sqlite_sequence`; tabel itu bukan tabel fitur tambahan aplikasi.

Nilai uang disimpan sebagai bilangan bulat rupiah. Tarif, harga satuan, dan
status member saat transaksi disimpan agar perubahan data master tidak
mengubah perhitungan tagihan lama.

## 4. Fitur dan tangkapan layar

Berikut fitur utama aplikasi beserta tangkapan layarnya.

### Menu utama

Menampilkan pilihan pengelolaan data, servis, dan opsi keluar.

![Menu utama](doc/screenshots/menu-utama.jpeg)

### Pengelolaan data

Menambah, melihat, mencari, mengubah, dan menghapus pelanggan, kendaraan,
mekanik, layanan, serta suku cadang.

![Pengelolaan data](doc/screenshots/data-master.jpeg)

### Proses servis

Mengelola catatan servis, status pengerjaan, dan rincian jasa.

![Proses servis](doc/screenshots/catatan-servis.jpeg)

### Pemakaian suku cadang

Mencatat barang yang digunakan dan menyesuaikan stoknya.

![Pemakaian suku cadang](doc/screenshots/pemakaian-suku.jpeg)

### Tagihan servis

Menampilkan biaya jasa, suku cadang, diskon member, dan total tagihan.

![Tagihan servis](doc/screenshots/tagihan.jpeg)

### Penanganan kesalahan

Menampilkan pesan saat data tidak valid, stok kurang, atau data tidak ditemukan.

![Penanganan kesalahan](doc/screenshots/penanganan-kesalahan.jpeg)

## 5. Pembagian tugas dan kontribusi

| Anggota | Branch | Tanggung jawab utama |
|---|---|---|
| Anggota 1 — Gusti Ngurah Panji Widyastantra (2501010022) | `model-oop-panji` | Class domain, empat pilar OOP, validasi, dan custom exception. Menyiapkan penjelasan class untuk laporan. |
| Anggota 2 — I Wayan Sadu Windhuarta (2501010010) | `database-sadu` | Koneksi SQLite, delapan tabel, hubungan data, CRUD repository, dan menu percobaan CRUD. Menyiapkan penjelasan struktur database untuk laporan. |
| Anggota 3 — I Putu Surya Saputra (2501010019) | `surya` | Service, alur servis, transaksi penggunaan stok, dan tampilan TUI Rich. Menyiapkan penjelasan fitur dan cara menjalankan. |
| Seluruh anggota | Branch masing-masing | Pengujian integrasi, laporan akhir, tangkapan layar. |

## 6. Instalasi dan cara menjalankan

### Persiapan di Windows

Pasang Python 3 dan Git terlebih dahulu. SQLite tersedia bersama Python melalui
modul `sqlite3`. Rich dipasang melalui `requirements.txt`. DB Browser for SQLite
bersifat opsional; aplikasi memakai file database lokal.

Untuk menyiapkan salinan baru proyek:

```bash
git clone https://github.com/WayanSadu/UAS-PBO-BengkelKendaraan.git
cd UAS-PBO-BengkelKendaraan
py -m venv .venv
./.venv/Scripts/python.exe -m pip install -r requirements.txt
```

Jika proyek sudah di-clone, gunakan folder proyek yang sudah ada. Perintah
berikut memakai Python dari `.venv` secara langsung sehingga tidak memerlukan
aktivasi terminal terlebih dahulu.

### Menyiapkan database

```bash
./.venv/Scripts/python.exe database.py
```

Program membuat `data/bengkel.db` dan seluruh tabel jika belum ada. Pembuatan
tabel tidak memasukkan data contoh otomatis dan tidak menghapus isi tabel yang
sudah ada. File `.db` diabaikan oleh Git; setiap komputer menggunakan data lokal
masing-masing. Menjalankan penyiapan di komputer baru menghasilkan tabel kosong.

### Menjalankan aplikasi

Jalankan perintah berikut dari folder proyek:

```bash
./.venv/Scripts/python.exe main.py
```

Menu utama menyediakan pengelolaan pelanggan, kendaraan, mekanik, layanan,
suku cadang, serta catatan servis dan tagihan. Pilih `0` untuk keluar.

Urutan penggunaan:
1. Daftarkan pelanggan dan kendaraannya.
2. Siapkan data mekanik, layanan, dan suku cadang.
3. Buat catatan servis dengan memilih pelanggan, kendaraan, dan mekanik.
4. Ubah status menjadi `dikerjakan`, kemudian tambahkan jasa dan suku cadang.
5. Periksa tagihan dan ubah status menjadi `selesai`.
6. Setelah pembayaran diterima, ubah status menjadi `dibayar`.

### Menu percobaan CRUD, opsional

Untuk mencoba operasi repository selama pengembangan:

```bash
./.venv/Scripts/python.exe uji_repository.py
```