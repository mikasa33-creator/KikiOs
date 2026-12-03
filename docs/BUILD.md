# Build KikiOS

Panduan ini mengikuti alur build yang dipakai repository saat ini: Debian 13 (Trixie), arsitektur amd64, dan `live-build`.

## Persiapan

- Host build Debian 13 (Trixie) amd64 atau runner Ubuntu yang kompatibel.
- Hak akses root untuk proses live-build.
- Ruang kosong minimal 20 GB secara default. Ubah melalui variabel `MIN_FREE_GB` jika diperlukan.
- Koneksi internet untuk mengunduh paket Debian.

Pasang dependensi:

```bash
sudo ./scripts/install-build-deps.sh
```

## Menjalankan build

Dari direktori utama repository:

```bash
sudo ./build-kikios.sh
```

Script akan memeriksa ruang disk, membersihkan direktori hasil build yang dikenal, menjalankan `auto/config` dengan lingkungan yang dibatasi, menyiapkan template ISOLINUX lokal, lalu menjalankan `lb build`.

Hasil yang diharapkan:

- ISO berada di direktori `output/`.
- Log lengkap berada di `kikios-build.log`.

Nama ISO mengikuti konfigurasi live-build; jangan mengasumsikan nama file tertentu.

## Pemeriksaan setelah build

Periksa metadata dan struktur ISO:

```bash
./scripts/test-iso.sh output/NAMA-FILE.iso
```

Pemeriksaan tersebut hanya memvalidasi metadata/struktur dasar ISO. Itu **bukan** bukti bahwa ISO dapat boot atau installer berhasil.

Sebelum rilis, lakukan pengujian di mesin virtual:
1. Boot BIOS/Legacy.
2. Boot UEFI.
3. Uji sesi live XFCE, jaringan, audio, dan perangkat input.
4. Uji Calamares di lingkungan virtual dengan disk uji kosong.
5. Catat hasil, konfigurasi VM, dan masalah yang ditemukan.

Jangan menguji installer pada komputer utama atau disk yang berisi data penting.

## Mengubah konfigurasi

- Pengaturan live-build utama: `auto/config`.
- Daftar paket desktop: `config/package-lists/`.
- Hook chroot: `config/hooks/live/`.
- Branding: `branding/` dan konfigurasi terkait di `config/`.

Setelah mengubah konfigurasi, jalankan ulang `build-kikios.sh`. Script membersihkan direktori build yang dikelolanya sebelum konfigurasi ulang.

## Catatan bootloader

Build script menyiapkan salinan lokal template ISOLINUX di `config/bootloaders/isolinux/`. Folder ini merupakan hasil persiapan build dan diabaikan Git. Salinan dibuat ulang pada setiap build agar file template lama tidak tertinggal. Aset SVG opsional dihilangkan untuk menghindari ketergantungan pada perintah `rsvg` lama yang tidak tersedia pada lingkungan build modern.

## Jika build gagal

- Simpan `kikios-build.log`.
- Baca pesan error pertama yang menyebabkan proses berhenti, bukan hanya baris terakhir.
- Periksa nama dan ketersediaan paket di Debian Trixie.
- Lihat [TROUBLESHOOTING.md](TROUBLESHOOTING.md) untuk masalah build yang pernah ditemui.
- Jangan menyatakan ISO siap rilis sebelum boot BIOS/UEFI dan uji installer selesai.
