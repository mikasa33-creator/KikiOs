#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
RESOLVER="${ROOT}/scripts/resolve-version.sh"

fail() {
  echo "FAIL: $*" >&2
  exit 1
}

assert_eq() {
  local expected="$1"
  local actual="$2"
  local label="$3"
  if [[ "$expected" != "$actual" ]]; then
    fail "${label}: expected '${expected}', got '${actual}'"
  fi
}

# 1. read-base reads VERSION cleanly
base="$(bash "$RESOLVER" read-base "${ROOT}/VERSION")"
[[ "$base" =~ ^[0-9]+\.[0-9]+\.[0-9]+([.-][A-Za-z0-9.-]+)?$ ]] || fail "read-base returned invalid version: ${base}"

# 2. parse-beta-tag accepts valid beta tags and rejects stable/malformed tags
assert_eq "1.0.0" "$(bash "$RESOLVER" parse-beta-tag v1.0.0-beta.1)" "parse valid beta tag"
assert_eq "1.2.3" "$(bash "$RESOLVER" parse-beta-tag v1.2.3-beta.12)" "parse multi-digit beta tag"
if bash "$RESOLVER" parse-beta-tag v1.0.0 >/dev/null 2>&1; then
  fail "stable tag v1.0.0 must be rejected by parse-beta-tag"
fi
if bash "$RESOLVER" parse-beta-tag v1.0.0-rc.1 >/dev/null 2>&1; then
  fail "rc tag v1.0.0-rc.1 must be rejected by parse-beta-tag"
fi

# 3. next-beta-tag starts at beta.1 and sorts numerically (beta.9 -> beta.10)
assert_eq "v1.0.0-beta.1" "$(printf '' | bash "$RESOLVER" next-beta-tag 1.0.0)" "empty tags -> beta.1"
tags=$'refs/tags/v1.0.0-beta.1\nrefs/tags/v1.0.0-beta.2\nrefs/tags/v1.0.0-beta.9\nv1.0.0-beta.08\nrefs/tags/v2.0.0-beta.99\nv1.0.0\ninvalid-tag'
assert_eq "v1.0.0-beta.10" "$(printf '%s\n' "$tags" | bash "$RESOLVER" next-beta-tag 1.0.0)" "numeric bump -> beta.10"
assert_eq "v1.1.0-beta.1" "$(printf '%s\n' "$tags" | bash "$RESOLVER" next-beta-tag 1.1.0)" "new base version -> beta.1"

# 4. sync-files updates os-release, branding.desc, and etc/issue in isolation
tmp_dir="$(mktemp -d)"
trap 'rm -rf "$tmp_dir"' EXIT
mkdir -p "${tmp_dir}/config/includes.chroot/usr/share/kikios/calamares/usr/lib"
mkdir -p "${tmp_dir}/config/includes.chroot/usr/share/kikios/calamares/etc/calamares/branding/kikios"
mkdir -p "${tmp_dir}/config/includes.chroot/etc"
cp "${ROOT}/config/includes.chroot/usr/share/kikios/calamares/usr/lib/os-release" \
   "${tmp_dir}/config/includes.chroot/usr/share/kikios/calamares/usr/lib/os-release"
cp "${ROOT}/config/includes.chroot/usr/share/kikios/calamares/etc/calamares/branding/kikios/branding.desc" \
   "${tmp_dir}/config/includes.chroot/usr/share/kikios/calamares/etc/calamares/branding/kikios/branding.desc"
cp "${ROOT}/config/includes.chroot/etc/issue" \
   "${tmp_dir}/config/includes.chroot/etc/issue"

bash "$RESOLVER" sync-files "2.3.4" "$tmp_dir"
grep -Fqx 'VERSION="2.3.4"' "${tmp_dir}/config/includes.chroot/usr/share/kikios/calamares/usr/lib/os-release" || fail "os-release VERSION not synced"
grep -Fqx 'VERSION_ID="2.3.4"' "${tmp_dir}/config/includes.chroot/usr/share/kikios/calamares/usr/lib/os-release" || fail "os-release VERSION_ID not synced"
grep -Fq 'PRETTY_NAME="KikiOS 2.3.4 ' "${tmp_dir}/config/includes.chroot/usr/share/kikios/calamares/usr/lib/os-release" || fail "os-release PRETTY_NAME not synced"
grep -Fq 'version: "2.3.4"' "${tmp_dir}/config/includes.chroot/usr/share/kikios/calamares/etc/calamares/branding/kikios/branding.desc" || fail "branding version not synced"
grep -Fq 'shortVersion: "2.3.4"' "${tmp_dir}/config/includes.chroot/usr/share/kikios/calamares/etc/calamares/branding/kikios/branding.desc" || fail "branding shortVersion not synced"
grep -Fq 'versionedName: KikiOS 2.3.4' "${tmp_dir}/config/includes.chroot/usr/share/kikios/calamares/etc/calamares/branding/kikios/branding.desc" || fail "branding versionedName not synced"
grep -Fq 'shortVersionedName: KikiOS 2.3.4' "${tmp_dir}/config/includes.chroot/usr/share/kikios/calamares/etc/calamares/branding/kikios/branding.desc" || fail "branding shortVersionedName not synced"
grep -Fq 'KikiOS 2.3.4 \n \l' "${tmp_dir}/config/includes.chroot/etc/issue" || fail "etc/issue version not synced"

echo "PASS: auto-version resolution, tag bump, and metadata sync checks passed."
