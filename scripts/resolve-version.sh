#!/usr/bin/env bash
# KikiOS version resolution and synchronization helper.
# Usage:
#   scripts/resolve-version.sh read-base [VERSION_FILE]
#   scripts/resolve-version.sh parse-beta-tag <TAG>
#   scripts/resolve-version.sh next-beta-tag <BASE_VERSION>   # reads existing tags from stdin
#   scripts/resolve-version.sh sync-files <VERSION> [ROOT_DIR]
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DEFAULT_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"

SEMVER_RE='^[0-9]+\.[0-9]+\.[0-9]+([.-][A-Za-z0-9.-]+)?$'
BASE_SEMVER_RE='^[0-9]+\.[0-9]+\.[0-9]+$'
BETA_TAG_RE='^v([0-9]+\.[0-9]+\.[0-9]+)-beta\.([0-9]+)$'

die() {
  echo "[ERROR] $*" >&2
  exit 1
}

cmd_read_base() {
  local version_file="${1:-${DEFAULT_ROOT}/VERSION}"
  [[ -s "$version_file" ]] || die "VERSION file not found or empty: ${version_file}"
  local version
  version="$(tr -d '\r\n' < "$version_file" | sed 's/^[[:space:]]*//;s/[[:space:]]*$//')"
  [[ "$version" =~ $SEMVER_RE ]] || die "Invalid version in ${version_file}: ${version}"
  printf '%s\n' "$version"
}

cmd_parse_beta_tag() {
  local tag="${1:-}"
  [[ -n "$tag" ]] || die "Usage: resolve-version.sh parse-beta-tag <TAG>"
  [[ "$tag" =~ $BETA_TAG_RE ]] || die "Invalid beta release tag: ${tag} (expected format: vX.Y.Z-beta.N)"
  printf '%s\n' "${BASH_REMATCH[1]}"
}

cmd_next_beta_tag() {
  local base="${1:-}"
  [[ "$base" =~ $BASE_SEMVER_RE ]] || die "Base version must be X.Y.Z for auto beta tag, got: ${base}"
  local max_n=0
  local line tag_base tag_n
  while IFS= read -r line || [[ -n "$line" ]]; do
    line="$(printf '%s' "$line" | tr -d '\r' | sed 's/^[[:space:]]*//;s/[[:space:]]*$//')"
    line="${line#refs/tags/}"
    [[ -n "$line" ]] || continue
    if [[ "$line" =~ $BETA_TAG_RE ]]; then
      tag_base="${BASH_REMATCH[1]}"
      tag_n="${BASH_REMATCH[2]}"
      if [[ "$tag_base" == "$base" ]]; then
        # Force base-10 arithmetic so tags like beta.08 do not fail as octal.
        local num=$((10#$tag_n))
        if (( num > max_n )); then
          max_n=$num
        fi
      fi
    fi
  done
  printf 'v%s-beta.%d\n' "$base" "$((max_n + 1))"
}

cmd_sync_files() {
  local version="${1:-}"
  local root_dir="${2:-${DEFAULT_ROOT}}"
  [[ "$version" =~ $SEMVER_RE ]] || die "Invalid KikiOS version for sync: ${version}"

  local os_release="${root_dir}/config/includes.chroot/usr/share/kikios/calamares/usr/lib/os-release"
  local branding="${root_dir}/config/includes.chroot/usr/share/kikios/calamares/etc/calamares/branding/kikios/branding.desc"
  local issue_file="${root_dir}/config/includes.chroot/etc/issue"

  python3 - "$version" "$os_release" "$branding" "$issue_file" <<'PY'
import re
import sys
from pathlib import Path

version = sys.argv[1]
os_release_path, branding_path, issue_path = Path(sys.argv[2]), Path(sys.argv[3]), Path(sys.argv[4])

if os_release_path.is_file():
    text = os_release_path.read_text(encoding="utf-8")
    text = re.sub(r'^VERSION=".*"$', f'VERSION="{version}"', text, flags=re.MULTILINE)
    text = re.sub(r'^VERSION_ID=".*"$', f'VERSION_ID="{version}"', text, flags=re.MULTILINE)
    text = re.sub(
        r'^PRETTY_NAME="KikiOS [^ ]+ ',
        f'PRETTY_NAME="KikiOS {version} ',
        text,
        flags=re.MULTILINE,
    )
    os_release_path.write_text(text, encoding="utf-8")

if branding_path.is_file():
    text = branding_path.read_text(encoding="utf-8")
    text = re.sub(r'^(\s*version:\s*)".*"$', rf'\1"{version}"', text, flags=re.MULTILINE)
    text = re.sub(r'^(\s*shortVersion:\s*)".*"$', rf'\1"{version}"', text, flags=re.MULTILINE)
    text = re.sub(r'^(\s*versionedName:\s*)KikiOS .*$', rf'\1KikiOS {version}', text, flags=re.MULTILINE)
    text = re.sub(r'^(\s*shortVersionedName:\s*)KikiOS .*$', rf'\1KikiOS {version}', text, flags=re.MULTILINE)
    branding_path.write_text(text, encoding="utf-8")

if issue_path.is_file():
    text = issue_path.read_text(encoding="utf-8")
    text = re.sub(r'^KikiOS [^\s\\]+', f'KikiOS {version}', text, flags=re.MULTILINE)
    issue_path.write_text(text, encoding="utf-8")
PY
}

subcommand="${1:-}"
shift || true
case "$subcommand" in
  read-base) cmd_read_base "$@" ;;
  parse-beta-tag) cmd_parse_beta_tag "$@" ;;
  next-beta-tag) cmd_next_beta_tag "$@" ;;
  sync-files) cmd_sync_files "$@" ;;
  *)
    die "Usage: $0 {read-base|parse-beta-tag|next-beta-tag|sync-files} [args...]"
    ;;
esac
