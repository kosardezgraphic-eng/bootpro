#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
OUT="${OUT_DIR:-$ROOT/build/boot/Tools}"
WORK="${WORK_DIR:-$ROOT/build/deps}"
VERSION="v2.9.0"
BINARY_SHA256="5f067ccdc4d084d5bf77b6c853bd0f8402dfc2b4cd1b103d358993ae97fae8e3"

mkdir -p "$OUT" "$WORK"
command -v curl >/dev/null || {
  echo "ERROR: curl is required to fetch the pinned wimboot release." >&2
  exit 1
}
command -v sha256sum >/dev/null || {
  echo "ERROR: sha256sum is required to verify wimboot." >&2
  exit 1
}

curl --fail --location --retry 3 \
  "https://github.com/ipxe/wimboot/releases/download/$VERSION/wimboot" \
  --output "$WORK/wimboot"
printf '%s  %s\n' "$BINARY_SHA256" "$WORK/wimboot" | sha256sum --check --status || {
  echo "ERROR: wimboot SHA-256 mismatch; refusing to install the binary." >&2
  exit 1
}
install -m 0644 "$WORK/wimboot" "$OUT/wimboot"

curl --fail --location --retry 3 \
  "https://github.com/ipxe/wimboot/archive/refs/tags/$VERSION.tar.gz" \
  --output "$WORK/wimboot-$VERSION.tar.gz"
install -m 0644 "$WORK/wimboot-$VERSION.tar.gz" "$OUT/wimboot-$VERSION-source.tar.gz"

printf '%s\n' \
  "wimboot release: $VERSION" \
  "binary sha256: $BINARY_SHA256" \
  "source archive: wimboot-$VERSION-source.tar.gz" \
  > "$OUT/wimboot-BUILD-INFO.txt"

echo "Verified wimboot $VERSION installed in $OUT"
