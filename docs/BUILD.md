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

Script akan memeriksa ruang disk, membersihkan direktori hasil build yang dikenal, menjalankan `auto/config` dengan lingkungan yang dibatasi, menyiapkan template ISOLINUX lokal, lalu menjalankan `lb build`. Konfigurasi memilih ISOLINUX untuk BIOS dan GRUB EFI untuk UEFI pada ISO amd64.

Hasil yang diharapkan:

- ISO dan checksum SHA-256 berada di direktori `output/`.
- Log lengkap berada di `kikios-build.log`.
- Nama ISO mengikuti pola `KikiOS-<VERSION>-Build<run>-A<attempt>-<UTC-date>-amd64.iso`. Versi utama dibaca dari `VERSION`; GitHub Actions memakai nomor run dan attempt, sedangkan build lokal memakai timestamp.
- ISO versi sebelumnya di `output/` dipertahankan.

Nama ISO mengikuti konfigurasi live-build; jangan mengasumsikan nama file tertentu.

## Pemeriksaan setelah build

Periksa metadata, struktur boot, dan payload root filesystem ISO:

```bash
./scripts/test-iso.sh output/NAMA-FILE.iso
```

Pemeriksaan memvalidasi entri El Torito BIOS (`-b`) dan UEFI (`-e`), kernel Linux, initrd, keterbacaan `filesystem.squashfs`, serta keberadaan file penting KikiOS di dalam root filesystem (wallpaper, logo, XFCE panel/dock, KikiMonitor, Plymouth, Calamares, dan SharkPlay). Itu **bukan** bukti bahwa ISO benar-benar dapat boot di semua firmware, desktop tampil benar, atau installer berhasil.

Sebelum rilis, lakukan pengujian di mesin virtual:
1. Boot BIOS/Legacy.
2. Boot UEFI (non-Secure Boot dan Secure Boot bila tersedia).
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

Build script menyiapkan salinan lokal template ISOLINUX di `config/bootloaders/isolinux/`. Konfigurasi live-build secara eksplisit mengaktifkan `syslinux` dan `grub-efi`, sehingga ISO amd64 seharusnya memiliki jalur boot BIOS dan UEFI. Folder ini merupakan hasil persiapan build dan diabaikan Git. Salinan dibuat ulang pada setiap build agar file template lama tidak tertinggal. Aset SVG opsional dihilangkan untuk menghindari ketergantungan pada perintah `rsvg` lama yang tidak tersedia pada lingkungan build modern.

## Jika build gagal

- Simpan `kikios-build.log`.
- Baca pesan error pertama yang menyebabkan proses berhenti, bukan hanya baris terakhir.
- Periksa nama dan ketersediaan paket di Debian Trixie.
- Lihat [TROUBLESHOOTING.md](TROUBLESHOOTING.md) untuk masalah build yang pernah ditemui.
- Jangan menyatakan ISO siap rilis sebelum boot BIOS/UEFI dan uji installer selesai.
