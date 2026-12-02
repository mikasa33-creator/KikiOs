
#!/usr/bin/env bash
set -Eeuo pipefail

# ==========================================
# KIKIOS ISO BUILDER
# Debian 13 | AMD64 | XFCE
# ==========================================

VERSION="1.0"
ARCH="amd64"
OUTPUT_DIR="output"
ISO_NAME="KikiOS-${VERSION}-${ARCH}.iso"
LOG_FILE="kikios-build.log"

log() {
    echo -e "\n[KikiOS] $*"
}

fail() {
    echo "[ERROR] $*" >&2
    exit 1
}

# Pastikan dijalankan dari root project
if [[ ! -d "config" ]]; then
    fail "Folder config tidak ditemukan. Jalankan script dari direktori utama source KikiOS."
fi

# live-build membutuhkan hak akses root
if [[ "$EUID" -ne 0 ]]; then
    echo "Jalankan dengan: sudo ./build-kikios.sh"
    exit 1
fi

log "Memeriksa sistem..."

if ! command -v apt-get >/dev/null 2>&1; then
    fail "Script ini dirancang untuk Debian/Ubuntu."
fi

if [[ "$(dpkg --print-architecture)" != "$ARCH" ]]; then
    fail "Build ini membutuhkan host AMD64."
fi

# Periksa ruang disk
AVAILABLE_GB=$(df -BG . | awk 'NR==2 {gsub("G","",$4); print $4}')

if (( AVAILABLE_GB < 25 )); then
    fail "Ruang kosong kurang dari 25 GB."
fi

# Install dependensi
log "Memeriksa dependensi..."

apt-get update

apt-get install -y \
    live-build \
    debootstrap \
    squashfs-tools \
    xorriso \
    isolinux \
    syslinux-common \
    dosfstools \
    rsync \
    ca-certificates

# Buat direktori output
mkdir -p "$OUTPUT_DIR"

# Build ISO
log "Memulai proses build KikiOS..."
log "Log tersimpan di $LOG_FILE"

set +e
lb build 2>&1 | tee "$LOG_FILE"
BUILD_STATUS=${PIPESTATUS[0]}
set -e

if (( BUILD_STATUS != 0 )); then
    fail "Build gagal. Periksa $LOG_FILE."
fi

# Cari hasil ISO
ISO_SOURCE=""

for candidate in \
    binary.hybrid.iso \
    live-image-amd64.hybrid.iso \
    binary.iso
do
    if [[ -f "$candidate" ]]; then
        ISO_SOURCE="$candidate"
        break
    fi
done

if [[ -z "$ISO_SOURCE" ]]; then
    fail "Build selesai tetapi file ISO tidak ditemukan."
fi

# Simpan hasil
cp "$ISO_SOURCE" "$OUTPUT_DIR/$ISO_NAME"

# Validasi file
if ! xorriso -indev "$OUTPUT_DIR/$ISO_NAME" -toc 2>&1; then
    fail "Validasi ISO gagal."
fi

log "BUILD BERHASIL!"
echo
echo "ISO: $OUTPUT_DIR/$ISO_NAME"
echo "Ukuran: $(du -h "$OUTPUT_DIR/$ISO_NAME" | cut -f1)"
echo
