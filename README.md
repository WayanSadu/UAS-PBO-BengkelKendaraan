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

**Status draf:** fitur dapat dicoba melalui `uji_repository.py`. Menu utama Rich
masih dikembangkan; tangkapan layar dan nama lengkap anggota 1 serta 3 belum dilengkapi.

### Teknologi dan struktur proyek

| Teknologi | Kegunaan |
|---|---|
| Python 3 | Bahasa pemrograman dan penerapan OOP. |
| SQLite melalui modul `sqlite3` | Penyimpanan data lokal dan transaksi. |
| Rich | Formulir input dan tampilan tabel pada aplikasi utama yang dikembangkan. |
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
│   ├── diagram_kelas.md
│   └── screenshots/             # Tempat screenshot asli fitur
│       └── .gitkeep             # Menyimpan folder kosong di Git
└── data/                         # Dibuat otomatis ketika Database digunakan
    └── bengkel.db                # Database lokal, diabaikan oleh Git
```

`models.py` mengatur objek dan validasinya. Repository menjalankan query database.
`services.py` mengatur proses aplikasi dengan menggunakan model dan repository.
`main.py` disiapkan sebagai tampilan aplikasi utama. Menu `uji_repository.py`
digunakan untuk mencoba repository secara langsung selama pengembangan.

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
| `AplikasiBengkel` | `main.py` | Kerangka tampilan Rich yang menerima objek service. Menu lengkap masih dikembangkan. |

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
Menu percobaan menangkap exception dan menampilkan pesan; koneksi ditutup
melalui `finally`. Pada penyiapan database, `else` menampilkan keberhasilan.

### Diagram kelas

Diagram ini menampilkan **sembilan class utama beserta atribut utamanya**.
`DataBerkode` ikut ditampilkan agar kode dan nama yang diwarisi oleh pelanggan,
mekanik, layanan, serta suku cadang terlihat jelas.

```mermaid
classDiagram
    direction TB

    class DataBerkode {
        -str __kode
        -str __nama
        +__init__(kode, nama)
    }
    class Pelanggan {
        -bool __member
        +__init__(kode, nama, member)
    }
    class Mekanik
    class Layanan {
        -int __tarif_dasar
        +__init__(kode, nama, tarif_dasar)
    }
    class SukuCadang {
        -int __harga
        -int __stok
        +__init__(kode, nama, harga, stok)
        +ambil(jumlah)
    }
    class Kendaraan {
        <<abstract>>
        -str __plat_nomor
        -str __merek
        -str __pelanggan_kode
        +__init__(plat_nomor, merek, pelanggan_kode)
        +tarif_jasa(layanan)*
    }
    class Motor {
        +FAKTOR_JASA = 1
        +tarif_jasa(layanan)
    }
    class Mobil {
        +FAKTOR_JASA = 2
        +tarif_jasa(layanan)
    }
    class WorkOrder {
        -__id
        -Pelanggan __pelanggan
        -Kendaraan __kendaraan
        -Mekanik __mekanik
        -str __status
        -bool __member_saat_transaksi
        -RincianWorkOrder __rincian
        +__init__(pelanggan, kendaraan, mekanik)
        +ubah_status(tujuan)
        +tambah_layanan(layanan)
        +pakai_suku(suku, jumlah)
        +total()
    }

    DataBerkode <|-- Pelanggan
    DataBerkode <|-- Mekanik
    DataBerkode <|-- Layanan
    DataBerkode <|-- SukuCadang
    Kendaraan <|-- Motor
    Kendaraan <|-- Mobil
    Pelanggan "1" -- "0..*" Kendaraan : pemilik melalui kode
    WorkOrder --> Pelanggan : pelanggan servis
    WorkOrder --> Kendaraan : kendaraan servis
    WorkOrder --> Mekanik : penanggung jawab
    WorkOrder ..> Layanan : tambah_layanan
    WorkOrder ..> SukuCadang : pakai_suku
    note for Mekanik "Kode, nama, dan constructor diwarisi dari DataBerkode"
```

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

Tambahkan screenshot asli aplikasi di folder `doc/screenshots/` sesuai nama file berikut.
Gambar di bawah masih berupa template; menu utama masih dikembangkan.

### Menu utama

Menampilkan pilihan pengelolaan data, servis, dan opsi keluar.

![Menu utama](doc/screenshots/menu-utama.png)

### Pengelolaan data

Menambah, melihat, mencari, mengubah, dan menghapus pelanggan, kendaraan,
mekanik, layanan, serta suku cadang.

![Pengelolaan data](doc/screenshots/data-master.png)

### Proses servis

Mengelola catatan servis, status pengerjaan, dan rincian jasa.

![Proses servis](doc/screenshots/catatan-servis.png)

### Pemakaian suku cadang

Mencatat barang yang digunakan dan menyesuaikan stoknya.

![Pemakaian suku cadang](doc/screenshots/pemakaian-suku.png)

### Tagihan servis

Menampilkan biaya jasa, suku cadang, diskon member, dan total tagihan.

![Tagihan servis](doc/screenshots/tagihan.png)

### Penanganan kesalahan

Menampilkan pesan saat data tidak valid, stok kurang, atau data tidak ditemukan.

![Penanganan kesalahan](doc/screenshots/penanganan-kesalahan.png)

## 5. Pembagian tugas dan kontribusi

| Anggota | Branch | Tanggung jawab utama |
|---|---|---|
| Anggota 1 — nama lengkap belum diisi | `model-oop-panji` | Class domain, empat pilar OOP, validasi, dan custom exception. Menyiapkan penjelasan class untuk laporan. |
| Wayan Sadu — anggota 2 | `database-sadu` | Koneksi SQLite, delapan tabel, hubungan data, CRUD repository, dan menu percobaan CRUD. Menyiapkan penjelasan struktur database untuk laporan. |
| Anggota 3 — nama lengkap belum diisi | `surya` | Service, alur servis, transaksi penggunaan stok, dan tampilan TUI Rich. Menyiapkan penjelasan fitur dan cara menjalankan. |
| Seluruh anggota | Branch masing-masing | Pengujian integrasi, laporan akhir, tangkapan layar, presentasi, dan pemahaman kode. |

Nama lengkap dan identitas akademik dilengkapi oleh kelompok. Tabel ini perlu
disesuaikan jika tanggung jawab atau kontribusi aktual berubah. Setiap anggota
melakukan commit dari akun masing-masing dan menggabungkan pekerjaan melalui
pull request. Riwayat commit dan PR pada repository menjadi bukti kontribusi.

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

### Menjalankan fitur yang sudah tersedia

```bash
./.venv/Scripts/python.exe uji_repository.py
```

Menu percobaan menyediakan pelanggan, mekanik, kendaraan, layanan, suku cadang,
catatan servis, rincian jasa, dan rincian suku cadang. Pilih `0` untuk kembali
atau keluar. Operasi pada menu menggunakan database lokal proyek.

Urutan mencoba satu servis: siapkan pelanggan, mekanik, kendaraan milik pelanggan,
layanan, dan suku cadang; buat servis; ubah status menjadi `dikerjakan`; tambahkan
jasa dan barang; periksa tagihan; kemudian ubah menjadi `selesai` dan `dibayar`.

### Aplikasi utama Rich

File masuk yang disiapkan untuk aplikasi utama adalah:

```bash
./.venv/Scripts/python.exe main.py
```

**Pada versi saat README ini dibuat, perintah tersebut belum membuka menu utama.**
`main.py` masih mendefinisikan kerangka class tampilan; perulangan menu, fungsi
penghubung database/service/repository, dan pemanggilan awal aplikasi masih
perlu diselesaikan oleh anggota 3. Perbarui petunjuk dan status ini setelah
aplikasi utama dapat dijalankan.
