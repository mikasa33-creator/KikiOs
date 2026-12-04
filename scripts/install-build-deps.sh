#!/bin/sh
set -eu

if [ "$(id -u)" -ne 0 ]; then
  echo "Run with sudo: sudo ./scripts/install-build-deps.sh" >&2
  exit 1
fi

# Ubuntu's live-build 3.0~a57 package does not understand --bootloaders.
# KikiOS targets Debian Trixie, so use the matching Debian live-build tool.
apt-get update
apt-get install -y debian-archive-keyring

install -d /etc/apt/sources.list.d
cat > /etc/apt/sources.list.d/kikios-debian-live-build.list <<'EOF'
deb [signed-by=/usr/share/keyrings/debian-archive-keyring.gpg] https://deb.debian.org/debian trixie main
EOF

apt-get update
apt-get install -y \
  debootstrap xorriso squashfs-tools \
  grub-pc-bin grub-efi-amd64-bin isolinux syslinux-common syslinux-utils \
  mtools dosfstools cpio git ca-certificates librsvg2-bin

# Select the Debian Trixie build tool explicitly instead of Ubuntu's older fork.
apt-get install -y live-build/trixie

LB_VERSION="$(dpkg-query -W -f='${Version}' live-build)"
echo "Using Debian Trixie live-build: ${LB_VERSION}"
if ! lb config --help 2>&1 | grep -q -- '--bootloaders'; then
  echo "Installed live-build does not expose the required --bootloaders option." >&2
  exit 1
fi
