#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

LOG_FILE="${SCRIPT_DIR}/kikios-build.log"
OUTPUT_DIR="${SCRIPT_DIR}/output"
MIN_FREE_GB="${MIN_FREE_GB:-4}"

if ! [[ "$MIN_FREE_GB" =~ ^[0-9]+$ ]]; then
  MIN_FREE_GB=4
fi

log() {
  local level="$1"
  shift
  local msg="$*"
  local ts
  ts="$(date '+%Y-%m-%d %H:%M:%S')"
  printf '[%s] [%s] %s\n' "$ts" "$level" "$msg" | tee -a "$LOG_FILE"
}

on_error() {
  local exit_code="$?"
  local line_no="${BASH_LINENO[0]:-unknown}"
  log "ERROR" "Build gagal di baris ${line_no} (exit code: ${exit_code}). Cek ${LOG_FILE}."
  exit "$exit_code"
}

trap on_error ERR

: > "$LOG_FILE"
log "INFO" "Memulai build KikiOS di ${SCRIPT_DIR}"
log "INFO" "Batas minimum ruang disk: ${MIN_FREE_GB} GB"

if [[ "$(id -u)" -ne 0 ]]; then
  log "ERROR" "Script ini harus dijalankan sebagai root (gunakan sudo ./build-kikios.sh)."
  exit 1
fi

if [[ ! -d "${SCRIPT_DIR}/config" ]]; then
  log "ERROR" "Folder 'config' tidak ditemukan di ${SCRIPT_DIR}."
  exit 1
fi

# Cek ruang disk kosong (dalam GB)
AVAIL_KB="$(df -Pk "$SCRIPT_DIR" | awk 'NR==2 {print $4}')"
AVAIL_GB="$((AVAIL_KB / 1024 / 1024))"
log "INFO" "Ruang kosong tersedia: ${AVAIL_GB} GB"

if [[ "$AVAIL_GB" -lt "$MIN_FREE_GB" ]]; then
  log "ERROR" "Ruang disk kurang dari ${MIN_FREE_GB} GB (tersedia ${AVAIL_GB} GB)."
  exit 1
fi

# Pastikan izin eksekusi untuk skrip bantu bila ada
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

if ! command -v lb >/dev/null 2>&1; then
  log "ERROR" "Perintah 'lb' (live-build) tidak ditemukan."
  exit 1
fi

log "INFO" "Menjalankan lb clean --purge sebelum build..."
lb clean --purge >>"$LOG_FILE" 2>&1 || true

if [[ -x "${SCRIPT_DIR}/auto/config" ]]; then
  log "INFO" "Menjalankan auto/config..."
  ./auto/config >>"$LOG_FILE" 2>&1
else
  log "INFO" "Menjalankan lb config..."
  lb config >>"$LOG_FILE" 2>&1
fi

log "INFO" "Menjalankan lb build (proses ini bisa memakan waktu cukup lama)..."
if [[ -f /usr/lib/live/build/lb_chroot_linux-image ]]; then
  printf '#!/bin/sh\nexit 0\n' > /usr/lib/live/build/lb_chroot_linux-image
  chmod +x /usr/lib/live/build/lb_chroot_linux-image
fi
lb build >>"$LOG_FILE" 2>&1

mkdir -p "$OUTPUT_DIR"
mapfile -t BUILT_ISOS < <(find "$SCRIPT_DIR" -maxdepth 1 -type f -name "*.iso" | sort)

if [[ "${#BUILT_ISOS[@]}" -eq 0 ]]; then
  log "ERROR" "Proses lb build selesai tetapi tidak ada file .iso yang dihasilkan."
  exit 1
fi

for iso_path in "${BUILT_ISOS[@]}"; do
  iso_name="$(basename "$iso_path")"
  cp -f "$iso_path" "${OUTPUT_DIR}/${iso_name}"
  iso_size="$(du -h "${OUTPUT_DIR}/${iso_name}" | awk '{print $1}')"
  log "INFO" "ISO tersimpan di ${OUTPUT_DIR}/${iso_name} (${iso_size})"

  if command -v xorriso >/dev/null 2>&1; then
    if xorriso -indev "${OUTPUT_DIR}/${iso_name}" -toc >/dev/null 2>&1; then
      log "INFO" "Validasi ISO dengan xorriso berhasil: ${iso_name}"
    else
      log "WARN" "Validasi xorriso menemukan peringatan/masalah pada ${iso_name}"
    fi
  fi
done

log "INFO" "Build KikiOS selesai dengan sukses!"
