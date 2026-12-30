#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

LOG_FILE="${SCRIPT_DIR}/kikios-build.log"
OUTPUT_DIR="${SCRIPT_DIR}/output"
MIN_FREE_GB="${MIN_FREE_GB:-20}"
VERSION_FILE="${SCRIPT_DIR}/VERSION"
if [[ -z "${KIKIOS_VERSION:-}" ]]; then
  KIKIOS_VERSION="$(bash "${SCRIPT_DIR}/scripts/resolve-version.sh" read-base "$VERSION_FILE")"
fi
if ! [[ "$KIKIOS_VERSION" =~ ^[0-9]+\.[0-9]+\.[0-9]+([.-][A-Za-z0-9.-]+)?$ ]]; then
  echo "[ERROR] Invalid KikiOS version: $KIKIOS_VERSION" >&2
  exit 1
fi
BUILD_DATE_UTC="${BUILD_DATE_UTC:-$(date -u +%Y%m%d)}"
if [[ -z "${KIKIOS_BUILD_ID:-}" ]]; then
  if [[ -n "${GITHUB_RUN_NUMBER:-}" ]]; then
    KIKIOS_BUILD_ID="${GITHUB_RUN_NUMBER}-A${GITHUB_RUN_ATTEMPT:-1}"
  else
    KIKIOS_BUILD_ID="local-$(date -u +%Y%m%d-%H%M%S)-$$"
  fi
fi
if ! [[ "$KIKIOS_BUILD_ID" =~ ^[A-Za-z0-9._-]+$ ]]; then
  echo "[ERROR] Invalid KIKIOS_BUILD_ID." >&2
  exit 1
fi
ISO_NAME="KikiOS-${KIKIOS_VERSION}-Build${KIKIOS_BUILD_ID}-${BUILD_DATE_UTC}-amd64.iso"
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
log INFO "Memulai build KikiOS ${KIKIOS_VERSION} (build ${KIKIOS_BUILD_ID}) di ${SCRIPT_DIR}"
log INFO "Nama ISO target: ${ISO_NAME}"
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

if ! command -v isohybrid >/dev/null 2>&1; then
  log ERROR "Perintah isohybrid tidak ditemukan. Pasang paket syslinux-utils."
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

if [[ -d "${SCRIPT_DIR}/config/includes.chroot/usr/local/bin" ]]; then
  find "${SCRIPT_DIR}/config/includes.chroot/usr/local/bin" -type f -exec chmod 0755 {} +
fi

LABWC_AUTOSTART="${SCRIPT_DIR}/config/includes.chroot/etc/skel/.config/labwc/autostart"
if [[ -f "$LABWC_AUTOSTART" ]]; then
  chmod 0755 "$LABWC_AUTOSTART"
fi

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
  KIKIOS_VERSION="$KIKIOS_VERSION" \
  KIKIOS_BUILD_ID="$KIKIOS_BUILD_ID" \
  ./auto/config >>"$LOG_FILE" 2>&1

# Jangan biarkan path checkout live-build mengubah lokasi template bootloader.
unset LIVE_BUILD

log INFO "Versi live-build: $(lb --version 2>&1 | head -n 1)"
log INFO "Memeriksa dan menormalkan template bootloader BIOS..."

# Ubuntu runner dapat mengemas template live-build sebagai symlink yang
# target relatifnya tidak valid. Arahkan template ke file paket yang nyata.
ISOLINUX_BIN="/usr/lib/ISOLINUX/isolinux.bin"
VESAMENU_BIN="/usr/lib/syslinux/modules/bios/vesamenu.c32"
ISOLINUX_TEMPLATE_DIR="/usr/share/live/build/bootloaders/isolinux"

if [[ ! -f "$ISOLINUX_BIN" ]]; then
  log ERROR "Biner ISOLINUX tidak ditemukan: $ISOLINUX_BIN"
  dpkg-query -L isolinux 2>&1 | tee -a "$LOG_FILE" || true
  exit 1
fi

if [[ ! -f "$VESAMENU_BIN" ]]; then
  log ERROR "Modul vesamenu BIOS tidak ditemukan: $VESAMENU_BIN"
  dpkg-query -L syslinux-common 2>&1 | tee -a "$LOG_FILE" || true
  exit 1
fi

install -d "$ISOLINUX_TEMPLATE_DIR"
ln -sfn "$ISOLINUX_BIN" "$ISOLINUX_TEMPLATE_DIR/isolinux.bin"
ln -sfn "$VESAMENU_BIN" "$ISOLINUX_TEMPLATE_DIR/vesamenu.c32"

for bootloader_file in \
  "$ISOLINUX_TEMPLATE_DIR/isolinux.bin" \
  "$ISOLINUX_TEMPLATE_DIR/vesamenu.c32"; do
  if [[ ! -f "$bootloader_file" ]]; then
    log ERROR "Template bootloader tidak valid: $bootloader_file"
    exit 1
  fi
  log INFO "OK: $bootloader_file -> $(readlink -f "$bootloader_file")"
done

log INFO "Menyiapkan local bootloader override untuk ISOLINUX..."
LIVE_BUILD_DIR="/usr/share/live/build"
LIVE_ISOLINUX_DIR="${LIVE_BUILD_DIR}/bootloaders/isolinux"
LOCAL_ISOLINUX_DIR="${SCRIPT_DIR}/config/bootloaders/isolinux"

# live-build memprioritaskan config/bootloaders/<bootloader> dibanding
# template bawaan paket. Salin seluruh template agar file pendukung ikut ada.
if [[ ! -d "$LIVE_ISOLINUX_DIR" ]]; then
  log ERROR "Direktori template sistem tidak ditemukan: $LIVE_ISOLINUX_DIR"
  exit 1
fi

for required_file in isolinux.bin isolinux.cfg vesamenu.c32; do
  if [[ ! -f "${LIVE_ISOLINUX_DIR}/${required_file}" ]]; then
    log ERROR "File template sistem tidak tersedia: ${LIVE_ISOLINUX_DIR}/${required_file}"
    exit 1
  fi
done

# Recreate the override on every run so removed template assets cannot linger.
rm -rf -- "$LOCAL_ISOLINUX_DIR"
install -d "$LOCAL_ISOLINUX_DIR"
cp -aL "${LIVE_ISOLINUX_DIR}/." "$LOCAL_ISOLINUX_DIR/"

# Ubuntu live-build 3.0~a57 checks for the removed legacy /usr/bin/rsvg
# whenever an SVG splash exists. Trixie ships rsvg-convert instead. The
# splash is optional, so omit SVG assets and keep bootloader operation portable.
find "$LOCAL_ISOLINUX_DIR" -type f -name "*.svg*" -delete

# live-build 3.0~a57 unconditionally extracts binary/isolinux/bootlogo
# in its Debian-mode Syslinux path, but only creates that archive in Ubuntu
# mode. Supply a valid empty newc archive; live-build can then repack it.
if ! command -v cpio >/dev/null 2>&1; then
  log ERROR "Perintah cpio tidak ditemukan. Pasang paket cpio."
  exit 1
fi
(
  cd "$LOCAL_ISOLINUX_DIR"
  printf '' | cpio --create --format=newc > bootlogo
)

# Apply KikiOS Tiger Shark Cyan title and menu colors for BIOS ISOLINUX boot menu.
if [[ -f "${LOCAL_ISOLINUX_DIR}/menu.cfg" ]]; then
  sed -i 's/^menu title .*/menu title KikiOS — Tiger Shark Cyan/' "${LOCAL_ISOLINUX_DIR}/menu.cfg"
fi
if [[ -f "${LOCAL_ISOLINUX_DIR}/stdmenu.cfg" ]]; then
  cat >> "${LOCAL_ISOLINUX_DIR}/stdmenu.cfg" <<'KIKIOS_SYSLINUX_COLORS'

menu color title   * #FF55EAF2 #00000000 std
menu color border  * #FF087E98 #00000000 std
menu color sel     * #FF071923 #FF55EAF2 none
menu color unsel   * #FFEAFBFF #00000000 std
menu color hotkey  * #FF55EAF2 #00000000 std
menu color hotsel  * #FF071923 #FF55EAF2 std
menu color help    * #FFA8DDE5 #00000000 std
menu color timeout * #FF55EAF2 #00000000 std
KIKIOS_SYSLINUX_COLORS
fi

for required_file in isolinux.bin isolinux.cfg vesamenu.c32; do
  if [[ ! -f "${LOCAL_ISOLINUX_DIR}/${required_file}" ]]; then
    log ERROR "Local bootloader override tidak lengkap: ${LOCAL_ISOLINUX_DIR}/${required_file}"
    exit 1
  fi
  log INFO "Local template OK: ${LOCAL_ISOLINUX_DIR}/${required_file}"
done

log INFO "Local override aktif: config/bootloaders/isolinux"

log INFO "Menyiapkan tema GRUB KikiOS Tiger Shark Cyan..."
GRUB_TEMPLATE_DIR="/usr/share/live/build/bootloaders/grub-pc"
LOCAL_GRUB_DIR="${SCRIPT_DIR}/config/bootloaders/grub-pc"
GRUB_THEME_DIR="${LOCAL_GRUB_DIR}/live-theme"
KIKIOS_LOGO="${SCRIPT_DIR}/branding/logo/610ce4fe-8aca-4b2a-9631-802557469274.png"

if [[ ! -d "$GRUB_TEMPLATE_DIR" ]]; then
  log ERROR "Template GRUB live-build tidak ditemukan: $GRUB_TEMPLATE_DIR"
  exit 1
fi

if [[ ! -f "${GRUB_TEMPLATE_DIR}/live-theme/theme.txt" ]]; then
  log ERROR "Template theme.txt GRUB tidak ditemukan."
  exit 1
fi

if [[ ! -f "$KIKIOS_LOGO" ]]; then
  log ERROR "Logo KikiOS tidak ditemukan: $KIKIOS_LOGO"
  exit 1
fi

# Salin template GRUB tanpa menghapus aset custom yang sudah dilacak di repo.
# Jangan gunakan rm -rf pada LOCAL_GRUB_DIR: background PNG manual berada di sini.
install -d "$LOCAL_GRUB_DIR"
cp -aL "${GRUB_TEMPLATE_DIR}/." "$LOCAL_GRUB_DIR/"

CUSTOM_GRUB_BG="${GRUB_THEME_DIR}/Hiu Neon di Lautan Digital.png"
if [[ ! -s "$CUSTOM_GRUB_BG" ]]; then
  log ERROR "Background GRUB KikiOS yang diunggah tidak ditemukan: $CUSTOM_GRUB_BG"
  exit 1
fi

# Pakai file PNG yang diunggah maintainer sebagai background aktual GRUB.
install -m 0644 "$CUSTOM_GRUB_BG" "${GRUB_THEME_DIR}/background.png"

cat > "${GRUB_THEME_DIR}/theme.txt" <<'KIKIOS_GRUB_THEME'
# KikiOS Tiger Shark Cyan — menu kiri, artwork kanan
desktop-image: "background.png"
desktop-color: "#071521"
title-text: "KikiOS"
title-font: "unicode"
title-color: "#EAFBFF"
message-font: "unicode"
message-color: "#A8DDE5"
terminal-font: "unicode"

+ label {
  left = 92
  top = 112
  width = 620
  height = 42
  text = "KIKIOS  •  TIGER SHARK"
  font = "unicode"
  color = "#55EAF2"
}

+ boot_menu {
  left = 92
  top = 430
  width = 650
  height = 330
  item_font = "unicode"
  item_color = "#FF5A65"
  selected_item_color = "#55EAF2"
  item_height = 48
  item_padding = 10
  icon_width = 0
  icon_height = 0
  item_icon_space = 0
  scrollbar = false
}
KIKIOS_GRUB_THEME

for required_file in "${GRUB_THEME_DIR}/theme.txt" "${GRUB_THEME_DIR}/background.png"; do
  if [[ ! -s "$required_file" ]]; then
    log ERROR "Aset tema GRUB tidak valid: $required_file"
    exit 1
  fi
  log INFO "GRUB theme asset OK: $required_file"
done

PNG_SIGNATURE="$(od -An -tx1 -N8 "${GRUB_THEME_DIR}/background.png" | tr -d ' \n')"
if [[ "$PNG_SIGNATURE" != "89504e470d0a1a0a" ]]; then
  log ERROR "Background GRUB bukan PNG valid."
  exit 1
fi
if ! cmp -s "$CUSTOM_GRUB_BG" "${GRUB_THEME_DIR}/background.png"; then
  log ERROR "Background GRUB hasil staging tidak identik dengan PNG yang diunggah."
  exit 1
fi
log INFO "Background GRUB KikiOS terverifikasi identik dengan artwork PNG unggahan."

GRUB_EFI_TEMPLATE_DIR="/usr/share/live/build/bootloaders/grub-efi"
LOCAL_GRUB_EFI_DIR="${SCRIPT_DIR}/config/bootloaders/grub-efi"
if [[ -d "$GRUB_EFI_TEMPLATE_DIR" ]]; then
  install -d "${LOCAL_GRUB_EFI_DIR}/live-theme"
  cp -aL "${GRUB_EFI_TEMPLATE_DIR}/." "$LOCAL_GRUB_EFI_DIR/"
  cp -f "${GRUB_THEME_DIR}/theme.txt" "${LOCAL_GRUB_EFI_DIR}/live-theme/theme.txt"
  cp -f "${GRUB_THEME_DIR}/background.png" "${LOCAL_GRUB_EFI_DIR}/live-theme/background.png"
  log INFO "Tema GRUB EFI KikiOS ikut disiapkan: config/bootloaders/grub-efi"
fi

log INFO "Tema GRUB KikiOS Tiger Shark Cyan siap digunakan."

log INFO "Memasang wallpaper KikiOS ke filesystem ISO..."
WALLPAPER_SOURCE="${SCRIPT_DIR}/branding/wallpaper"
WALLPAPER_TARGET="${SCRIPT_DIR}/config/includes.chroot/usr/share/backgrounds/kikios"
install -d "${WALLPAPER_TARGET}"
for wallpaper in kikios-default.png kikios-gaming.png kikios-minimal.png; do
  if [[ ! -s "${WALLPAPER_SOURCE}/${wallpaper}" ]]; then
    log ERROR "Wallpaper wajib tidak ditemukan: ${WALLPAPER_SOURCE}/${wallpaper}"
    exit 1
  fi
  install -m 0644 "${WALLPAPER_SOURCE}/${wallpaper}" "${WALLPAPER_TARGET}/${wallpaper}"
  if ! cmp -s "${WALLPAPER_SOURCE}/${wallpaper}" "${WALLPAPER_TARGET}/${wallpaper}"; then
    log ERROR "Wallpaper hasil staging tidak identik dengan sumber KikiOS: ${wallpaper}"
    exit 1
  fi
  PNG_SIGNATURE="$(od -An -tx1 -N8 "${WALLPAPER_TARGET}/${wallpaper}" | tr -d ' \n')"
  if [[ "$PNG_SIGNATURE" != "89504e470d0a1a0a" ]]; then
    log ERROR "Wallpaper bukan file PNG yang valid: ${wallpaper}"
    exit 1
  fi
  log INFO "Wallpaper KikiOS terverifikasi: /usr/share/backgrounds/kikios/${wallpaper}"
done

ICON_SOURCE="${SCRIPT_DIR}/branding/icons"
ICON_TARGET="${SCRIPT_DIR}/config/includes.chroot/usr/share/icons/kikios"
if [[ -d "$ICON_SOURCE" ]]; then
  install -d "$ICON_TARGET"
  find "$ICON_SOURCE" -maxdepth 1 -type f -name '*.png' -exec install -m 0644 {} "$ICON_TARGET/" \;
  ICON_COUNT="$(find "$ICON_TARGET" -maxdepth 1 -type f -name '*.png' | wc -l)"
  log INFO "Aset ikon kustom KikiOS disalin ke /usr/share/icons/kikios (${ICON_COUNT} file)."
fi

if grep -Fq 'KIKIOS-ISO-REDISTRIBUTION: ALLOWED' "$SCRIPT_DIR/products/game-assistant/LICENSE"; then
  log INFO "SharkPlay license permits ISO redistribution; staging application..."
  bash "$SCRIPT_DIR/scripts/stage-sharkplay.sh" "$SCRIPT_DIR" "$SCRIPT_DIR/config/includes.chroot"
else
  log WARN "SharkPlay excluded from ISO: current evaluation license does not permit redistribution."
  sh "$SCRIPT_DIR/scripts/unstage-sharkplay.sh" "$SCRIPT_DIR/config/includes.chroot"
fi
log INFO "Menyiapkan branding dan versi Calamares/os-release KikiOS (${KIKIOS_VERSION})..."
bash "${SCRIPT_DIR}/scripts/resolve-version.sh" sync-files "$KIKIOS_VERSION" "$SCRIPT_DIR"
CALAMARES_BRANDING_DIR="${SCRIPT_DIR}/config/includes.chroot/usr/share/kikios/calamares/etc/calamares/branding/kikios"
install -d "${CALAMARES_BRANDING_DIR}"
install -m 0644 "${KIKIOS_LOGO}" "${CALAMARES_BRANDING_DIR}/logo.png"
install -d "${SCRIPT_DIR}/config/includes.chroot/usr/share/pixmaps"
install -m 0644 "${KIKIOS_LOGO}" "${SCRIPT_DIR}/config/includes.chroot/usr/share/pixmaps/kikios-logo.png"
if [[ -s "${SCRIPT_DIR}/branding/logo/kikios-icon-256.png" ]]; then
  install -d "${SCRIPT_DIR}/config/includes.chroot/usr/share/icons/hicolor/256x256/apps"
  install -m 0644 "${SCRIPT_DIR}/branding/logo/kikios-icon-256.png" "${SCRIPT_DIR}/config/includes.chroot/usr/share/icons/hicolor/256x256/apps/kikios-logo.png"
fi
if [[ ! -s "${CALAMARES_BRANDING_DIR}/logo.png" ]]; then
  log ERROR "Logo branding Calamares tidak tersedia."
  exit 1
fi
log INFO "Branding Calamares KikiOS siap."

log INFO "SharkPlay siap dimasukkan ke image live."
log INFO "Memulai lb build (proses ini dapat memakan waktu lama)..."
# Sumber lokal di config/bootloaders/isolinux dipilih lebih dahulu oleh
# lb_binary_syslinux, sehingga proses tidak bergantung pada LIVE_BUILD/HOME.
unset LIVE_BUILD
lb build >>"$LOG_FILE" 2>&1

log INFO "Mendiagnosis kernel sumber dan kernel hasil binary stage..."
CHROOT_KERNEL="$(find "$SCRIPT_DIR/chroot/boot" -maxdepth 1 -type f -name 'vmlinuz-*' -print 2>/dev/null | sort -V | tail -n 1 || true)"
if [[ -n "$CHROOT_KERNEL" ]]; then
  BINARY_KERNEL="$SCRIPT_DIR/binary/live/$(basename "$CHROOT_KERNEL")"
  log INFO "Kernel sumber chroot: $CHROOT_KERNEL"
  if grub-file --is-x86-linux "$CHROOT_KERNEL"; then
    log INFO "Kernel chroot: valid menurut grub-file"
  else
    log ERROR "Kernel chroot tidak dikenali sebagai kernel Linux x86"
  fi

  if [[ -f "$BINARY_KERNEL" ]]; then
    log INFO "Kernel binary stage: $BINARY_KERNEL"
    if cmp -s "$CHROOT_KERNEL" "$BINARY_KERNEL"; then
      log INFO "Kernel chroot dan binary identik"
    else
      log ERROR "Kernel chroot dan binary berbeda; kemungkinan masalah terjadi saat live-build menyalin kernel"
      sha256sum "$CHROOT_KERNEL" "$BINARY_KERNEL" | tee -a "$LOG_FILE"
    fi
    if grub-file --is-x86-linux "$BINARY_KERNEL"; then
      log INFO "Kernel binary stage: valid menurut grub-file"
    else
      log ERROR "Kernel binary stage tidak dikenali sebagai kernel Linux x86"
    fi
  else
    log ERROR "Kernel hasil binary stage tidak ditemukan: $BINARY_KERNEL"
  fi
else
  log ERROR "Kernel sumber tidak ditemukan di chroot/boot"
fi

mkdir -p "$OUTPUT_DIR"
mapfile -t BUILT_ISOS < <(find "$SCRIPT_DIR" -maxdepth 1 -type f -name "*.iso" -print | sort)

if [[ "${#BUILT_ISOS[@]}" -ne 1 ]]; then
  log ERROR "Expected exactly one ISO from live-build, found ${#BUILT_ISOS[@]}."
  printf '%s\n' "${BUILT_ISOS[@]}" | tee -a "$LOG_FILE"
  exit 1
fi

iso_path="${BUILT_ISOS[0]}"
output_iso="${OUTPUT_DIR}/${ISO_NAME}"
cp -f "$iso_path" "$output_iso"
log INFO "Validating BIOS and UEFI boot entries: output/${ISO_NAME}"
bash "$SCRIPT_DIR/scripts/test-iso.sh" "$output_iso"
iso_size="$(du -h "$output_iso" | awk '{print $1}')"
log INFO "ISO saved: output/${ISO_NAME} (${iso_size})"
(
  cd "$OUTPUT_DIR"
  sha256sum "$ISO_NAME" > "${ISO_NAME}.sha256"
)
log INFO "SHA-256 saved: output/${ISO_NAME}.sha256"

log INFO "Generating package and copyright inventory from output/${ISO_NAME}"
sh "$SCRIPT_DIR/scripts/generate-iso-package-inventory.sh" "$output_iso" "$OUTPUT_DIR/licensing-report"
iso_sha256="$(sha256sum "$output_iso" | awk '{print $1}')"
{
  printf 'KikiOS version: %s\n' "$KIKIOS_VERSION"
  printf 'Build ID: %s\n' "$KIKIOS_BUILD_ID"
  printf 'UTC build date: %s\n' "$BUILD_DATE_UTC"
  printf 'ISO file: %s\n' "$ISO_NAME"
  printf 'ISO size bytes: %s\n' "$(stat -c '%s' "$output_iso")"
  printf 'SHA-256: %s\n' "$iso_sha256"
} > "$OUTPUT_DIR/${ISO_NAME}.build-info.txt"
log INFO "Build metadata saved: output/${ISO_NAME}.build-info.txt"

if command -v xorriso >/dev/null 2>&1; then
  if xorriso -indev "$output_iso" -toc >/dev/null 2>&1; then
    log INFO "ISO structure validation succeeded: ${ISO_NAME}"
  else
    log WARN "xorriso could not validate ISO structure: ${ISO_NAME}"
  fi
fi

log INFO "Build completed: output/${ISO_NAME}"
