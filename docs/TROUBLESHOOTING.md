# Troubleshooting KikiOS

Dokumen ini mencatat pemeriksaan untuk masalah build yang pernah muncul. Pesan error yang sama dapat memiliki penyebab berbeda; gunakan log dari run yang gagal sebagai sumber utama.

## Persiapan host

Pastikan dependensi build terpasang:

```bash
sudo ./scripts/install-build-deps.sh
```

Periksa ruang kosong:

```bash
df -h .
```

Build script membutuhkan hak root dan secara default mensyaratkan ruang kosong minimal 20 GB.

## live-build tidak ditemukan

Jika muncul pesan bahwa perintah `lb` tidak ditemukan, pasang dependensi build lalu periksa:

```bash
command -v lb
lb --version
```

## Template ISOLINUX tidak ditemukan

Pastikan paket `isolinux` dan `syslinux-common` terpasang:

```bash
dpkg-query -W isolinux syslinux-common
dpkg-query -L isolinux
dpkg-query -L syslinux-common
```

Build script memeriksa file ISOLINUX dan modul menu BIOS sebelum memulai proses live-build.

## Error `cannot open binary/isolinux/bootlogo`

Pada live-build 3.0~a57, jalur Syslinux mode Debian mencoba mengekstrak arsip `bootlogo` walaupun arsip itu tidak dibuat otomatis pada mode tersebut. Build script menambahkan arsip CPIO `newc` kosong ke template ISOLINUX lokal sebagai workaround. Pastikan paket `cpio` terpasang:

```bash
command -v cpio
sudo ./scripts/install-build-deps.sh
```

Jika error tetap muncul, periksa apakah file `config/bootloaders/isolinux/bootlogo` dibuat sebelum `lb build` berjalan.

## Error perintah rsvg

Sebagian versi live-build lama dapat mencoba menjalankan perintah `rsvg`, sementara lingkungan Debian modern menyediakan tool yang berbeda. Build script menyiapkan override ISOLINUX lokal dan membuang aset SVG opsional dari salinan template.

Jika error ini masih muncul:
1. Periksa apakah log menyebut path aset SVG atau tahap bootloader.
2. Pastikan direktori `config/bootloaders/isolinux/` dibuat ulang oleh build script.
3. Simpan log lengkap dan versi `live-build` untuk analisis lebih lanjut.

Jangan menganggap masalah ini selesai sebelum workflow build benar-benar lolos.

## Paket tidak ditemukan

Periksa nama paket dan komponen repository:

```bash
apt-cache policy NAMA-PAKET
```

Pastikan paket memang tersedia untuk Debian Trixie amd64 dan komponen archive yang diaktifkan di konfigurasi.

## Build gagal

Ambil konteks error dari `kikios-build.log`:

```bash
tail -n 160 kikios-build.log
```

Cari error pertama yang relevan. Baris terakhir sering hanya menunjukkan proses induk berhenti setelah perintah sebelumnya gagal.

## ISO dihasilkan tetapi belum teruji

Jalankan pemeriksaan metadata:

```bash
./scripts/test-iso.sh output/NAMA-FILE.iso
```

Kemudian uji boot BIOS dan UEFI di VM, lanjutkan dengan pengujian sesi live dan installer. Pemeriksaan metadata saja tidak membuktikan ISO dapat digunakan.
