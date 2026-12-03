#!/bin/sh
set -eu
if [ "$(id -u)" -ne 0 ]; then
  echo "Run with sudo: sudo ./scripts/install-build-deps.sh" >&2
  exit 1
fi
apt-get update
apt-get install -y \
  live-build debootstrap xorriso squashfs-tools \
  grub-pc-bin grub-efi-amd64-bin isolinux syslinux-common syslinux-utils \
  mtools dosfstools cpio git ca-certificates
