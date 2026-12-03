#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

LOG_FILE="${SCRIPT_DIR}/kikios-build.log"
OUTPUT_DIR="${SCRIPT_DIR}/output"
MIN_FREE_GB="${MIN_FREE_GB:-20}"
ERROR_HANDLED=0

if ! [[ "$MIN_FREE_GB" =~ ^[0-9]+$ ]]; then
  MIN_FREE_GB=20
fi

log() {
  local level="$1"
  shift
  printf '[%s] [%s] %s\n' "$(date '+%Y-%m-%d %H:%M:%S')" "$level" "$*" | tee -a "$LOG_FILE"
}

on_error() {
  local exit_code=$?
  local line_no="${BASH_LINENO[0]:-unknown}"
  trap - ERR
  if [[ "$ERROR_HANDLED" -eq 0 ]]; then
    ERROR_HANDLED=1
    printf '[%s] [ERROR] Build gagal di baris %s (exit code: %s). Cek %s.\n' \
      "$(date '+%Y-%m-%d %H:%M:%S')" "$line_no" "$exit_code" "$LOG_FILE" >> "$LOG_FILE"
  fi
  exit "$exit_code"
}
trap on_error ERR

: > "$LOG_FILE"
log INFO "Memulai build KikiOS di ${SCRIPT_DIR}"
log INFO "Batas minimum ruang disk: ${MIN_FREE_GB} GB"

if [[ "$(id -u)" -ne 0 ]]; then
  log ERROR "Jalankan dengan hak root: sudo ./build-kikios.sh"
  exit 1
fi

if [[ ! -d "${SCRIPT_DIR}/config" ]]; then
  log ERROR "Folder config tidak ditemukan."
  exit 1
fi

if ! command -v lb >/dev/null 2>&1; then
  log ERROR "Perintah lb (live-build) tidak ditemukan."
  exit 1
fi

AVAIL_KB="$(df -Pk "$SCRIPT_DIR" | awk 'NR==2 {print $4}')"
AVAIL_GB="$((AVAIL_KB / 1024 / 1024))"
log INFO "Ruang kosong tersedia: ${AVAIL_GB} GB"

if [[ "$AVAIL_GB" -lt "$MIN_FREE_GB" ]]; then
  log ERROR "Ruang disk kurang dari ${MIN_FREE_GB} GB (tersedia ${AVAIL_GB} GB)."
  exit 1
fi

for helper_dir in auto scripts config/hooks/live; do
  if [[ -d "${SCRIPT_DIR}/${helper_dir}" ]]; then
    find "${SCRIPT_DIR}/${helper_dir}" -type f -name "*.sh" -exec chmod +x {} + 2>/dev/null || true
    find "${SCRIPT_DIR}/${helper_dir}" -type f -name "*.chroot" -exec chmod +x {} + 2>/dev/null || true
  fi
done

for auto_script in auto/config auto/build auto/clean; do
  if [[ -f "${SCRIPT_DIR}/${auto_script}" ]]; then
    chmod +x "${SCRIPT_DIR}/${auto_script}"
  fi
done

log INFO "Membersihkan hasil build lama secara langsung (tanpa lb clean --purge)..."
# Hindari pemanggilan auto/clean melalui lb_clean. Penghapusan dibatasi ke
# direktori/file hasil build di root repo; folder output dan source tetap aman.
for generated_dir in .build cache chroot binary; do
  if [[ -e "${SCRIPT_DIR}/${generated_dir}" || -L "${SCRIPT_DIR}/${generated_dir}" ]]; then
    rm -rf -- "${SCRIPT_DIR}/${generated_dir}"
  fi
done

find "$SCRIPT_DIR" -mindepth 1 -maxdepth 1 -type d -name 'live-image-*' -prune -exec rm -rf -- {} +
find "$SCRIPT_DIR" -mindepth 1 -maxdepth 1 -type f -name '*.iso' -delete

log INFO "Menerapkan konfigurasi live-build..."
env -i \
  PATH="/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin" \
  HOME="/root" \
  USER="root" \
  LOGNAME="root" \
  TERM="${TERM:-dumb}" \
  ./auto/config >>"$LOG_FILE" 2>&1

# Jangan biarkan path checkout live-build mengubah lokasi template bootloader.
unset LIVE_BUILD

log INFO "Versi live-build: $(lb --version 2>&1 | head -n 1)"
log INFO "Memeriksa dependensi bootloader BIOS..."
BOOTLOADER_FILES=(
  "/usr/share/live/build/bootloaders/isolinux/isolinux.bin"
  "/usr/share/live/build/bootloaders/syslinux_common/vesamenu.c32"
)
for bootloader_file in "${BOOTLOADER_FILES[@]}"; do
  if [[ ! -e "$bootloader_file" ]]; then
    log ERROR "File bootloader tidak tersedia: $bootloader_file"
    log ERROR "Paket pemilik/path terkait:"
    dpkg-query -S "$bootloader_file" 2>&1 | tee -a "$LOG_FILE" || true
    log ERROR "Lokasi bootloader yang ditemukan:"
    find /usr/share/live/build/bootloaders /usr/lib/ISOLINUX /usr/lib/syslinux \\
      \( -name isolinux.bin -o -name vesamenu.c32 \) -print 2>/dev/null | tee -a "$LOG_FILE" || true
    log ERROR "Pastikan paket isolinux dan syslinux-common terpasang."
    exit 1
  fi
  log INFO "OK: $bootloader_file -> $(readlink -f "$bootloader_file" 2>/dev/null || printf '%s' "$bootloader_file")"
done

log INFO "Memulai lb build (proses ini dapat memakan waktu lama)..."
env -u LIVE_BUILD lb build >>"$LOG_FILE" 2>&1

mkdir -p "$OUTPUT_DIR"
mapfile -t BUILT_ISOS < <(find "$SCRIPT_DIR" -maxdepth 1 -type f -name "*.iso" -print | sort)

if [[ "${#BUILT_ISOS[@]}" -eq 0 ]]; then
  log ERROR "lb build selesai tanpa menghasilkan file ISO."
  exit 1
fi

for iso_path in "${BUILT_ISOS[@]}"; do
  iso_name="$(basename "$iso_path")"
  cp -f "$iso_path" "${OUTPUT_DIR}/${iso_name}"
  iso_size="$(du -h "${OUTPUT_DIR}/${iso_name}" | awk '{print $1}')"
  log INFO "ISO tersimpan: output/${iso_name} (${iso_size})"

  if command -v xorriso >/dev/null 2>&1; then
    if xorriso -indev "${OUTPUT_DIR}/${iso_name}" -toc >/dev/null 2>&1; then
      log INFO "Validasi struktur ISO berhasil: ${iso_name}"
    else
      log WARN "xorriso tidak dapat memvalidasi struktur ISO: ${iso_name}"
    fi
  fi
done

log INFO "Build selesai dan ISO berhasil disalin ke folder output."
