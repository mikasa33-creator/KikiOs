#!/usr/bin/env bash
set -euo pipefail

lb config noauto \
  --mode debian \
  --distribution trixie \
  --architectures amd64 \
  --binary-image iso-hybrid \
  --archive-areas "main contrib non-free non-free-firmware" \
  --security false \
  --debian-installer false \
  --linux-flavours amd64 \
  --apt-recommends true \
  --firmware-binary true \
  --firmware-chroot true \
  --iso-application "KikiOS Live" \
  --iso-publisher "KikiOS Project" \
  --iso-volume "KIKIOS_1_0" \
  --bootappend-live "boot=live components hostname=kikios username=kiki" \
  "${@}"