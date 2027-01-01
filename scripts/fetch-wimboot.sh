#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
OUT="${OUT_DIR:-$ROOT/build/boot/Tools}"
UEFI_TOOLS="$ROOT/build/uefi/BootPro/Tools"
BIOS_TOOLS="$ROOT/build/bios/BootPro/Tools"
WORK="${WORK_DIR:-$ROOT/build/deps}"
VERSION="v2.9.0"
WIMBOOT_COMMIT="e5875648bd52a3b915ae54933d9adf8ac763baca"
BINARY_SHA256="5f067ccdc4d084d5bf77b6c853bd0f8402dfc2b4cd1b103d358993ae97fae8e3"

mkdir -p "$OUT" "$WORK" "$UEFI_TOOLS" "$BIOS_TOOLS"
for tool in curl sha256sum tar; do
  command -v "$tool" >/dev/null || {
    echo "ERROR: required tool missing: $tool" >&2
    exit 1
  }
done

# Fetch the exact release binary from the pinned source commit. GitHub's
# browser-download endpoint can return HTTP 403 to CI runners; the raw file
# in the release commit is the same published binary and is hash-verified below.
curl --fail --location --retry 3 --connect-timeout 20 --max-time 180 \
  "https://raw.githubusercontent.com/ipxe/wimboot/$WIMBOOT_COMMIT/src/wimboot.x86_64" \
  --output "$WORK/wimboot"
printf '%s  %s\n' "$BINARY_SHA256" "$WORK/wimboot" | sha256sum --check --status || {
  echo "ERROR: wimboot SHA-256 mismatch; refusing to install the binary." >&2
  exit 1
}
install -m 0644 "$WORK/wimboot" "$OUT/wimboot"
install -m 0644 "$WORK/wimboot" "$UEFI_TOOLS/wimboot"
install -m 0644 "$WORK/wimboot" "$BIOS_TOOLS/wimboot"

SOURCE_ARCHIVE="$WORK/wimboot-$WIMBOOT_COMMIT.tar.gz"
curl --fail --location --retry 3 --connect-timeout 20 --max-time 180 \
  "https://codeload.github.com/ipxe/wimboot/tar.gz/$WIMBOOT_COMMIT" \
  --output "$SOURCE_ARCHIVE"
tar -tzf "$SOURCE_ARCHIVE" >/dev/null
cp "$SOURCE_ARCHIVE" "$OUT/wimboot-2.9.0-source.tar.gz"

printf '%s\n' \
  "wimboot release: $VERSION" \
  "wimboot source commit: $WIMBOOT_COMMIT" \
  "binary sha256: $BINARY_SHA256" \
  "source archive: wimboot-2.9.0-source.tar.gz" \
  > "$OUT/wimboot-BUILD-INFO.txt"

cp "$OUT/wimboot-2.9.0-source.tar.gz" "$UEFI_TOOLS/"
cp "$OUT/wimboot-BUILD-INFO.txt" "$UEFI_TOOLS/"
cp "$OUT/wimboot-2.9.0-source.tar.gz" "$BIOS_TOOLS/"
cp "$OUT/wimboot-BUILD-INFO.txt" "$BIOS_TOOLS/"
echo "Verified wimboot $VERSION installed in $OUT, $UEFI_TOOLS and $BIOS_TOOLS"
