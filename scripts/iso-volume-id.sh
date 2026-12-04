#!/bin/sh
# Generate a deterministic ISO volume ID (maximum 32 characters).
set -eu
VERSION="${1:-}"
BUILD_ID="${2:-}"
if [ -z "$VERSION" ] || [ -z "$BUILD_ID" ]; then
  echo "Usage: $0 VERSION BUILD_ID" >&2
  exit 2
fi
VERSION_TOKEN="$(printf '%s' "$VERSION" | tr '[:lower:]' '[:upper:]' | tr -cd 'A-Z0-9_')"
BUILD_TOKEN="$(printf '%s' "$BUILD_ID" | tr '[:lower:]' '[:upper:]' | tr -cd 'A-Z0-9_')"
[ -n "$VERSION_TOKEN" ] && [ -n "$BUILD_TOKEN" ] || {
  echo "Version and build ID must contain alphanumeric characters." >&2
  exit 2
}
BUILD_TAIL="$(printf '%s' "$BUILD_TOKEN" | tail -c 8)"
VERSION_PREFIX="$(printf '%.8s' "$VERSION_TOKEN")"
IDENTITY_HASH="$(printf '%s' "$VERSION_TOKEN|$BUILD_TOKEN" | sha256sum | cut -c1-6 | tr '[:lower:]' '[:upper:]')"
LABEL="KIKIOS_${VERSION_PREFIX}_B${BUILD_TAIL}_${IDENTITY_HASH}"
if [ "${#LABEL}" -gt 32 ]; then
  echo "Internal error: generated ISO volume ID exceeds 32 characters." >&2
  exit 1
fi
printf '%s\n' "$LABEL"
