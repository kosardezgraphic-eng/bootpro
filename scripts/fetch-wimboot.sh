#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
OUT="${OUT_DIR:-$ROOT/build/boot/Tools}"
UEFI_TOOLS="$ROOT/build/uefi/BootPro/Tools"
BIOS_TOOLS="$ROOT/build/bios/BootPro/Tools"
WORK="${WORK_DIR:-$ROOT/build/deps}"
VERSION="v2.9.0"
WIMBOOT_COMMIT="e5875648bd52a3b915ae54933d9adf8ac763baca"

mkdir -p "$OUT" "$WORK" "$UEFI_TOOLS" "$BIOS_TOOLS"
for tool in curl sha256sum tar make gcc ld; do
  command -v "$tool" >/dev/null || {
    echo "ERROR: required tool missing: $tool" >&2
    exit 1
  }
done

# Build from the pinned upstream source instead of relying on the GitHub
# release-asset redirect, which may return HTTP 403 to CI. Secure Boot is
# intentionally disabled for BootPro v1, so the resulting EFI image remains
# unsigned. The source commit is pinned and included with the output.
SOURCE_ARCHIVE="$WORK/wimboot-$WIMBOOT_COMMIT.tar.gz"
SOURCE_DIR="$WORK/wimboot-$WIMBOOT_COMMIT"
curl --fail --location --retry 3 --connect-timeout 20 --max-time 180 \
  "https://codeload.github.com/ipxe/wimboot/tar.gz/$WIMBOOT_COMMIT" \
  --output "$SOURCE_ARCHIVE"
tar -tzf "$SOURCE_ARCHIVE" >/dev/null
tar -xzf "$SOURCE_ARCHIVE" -C "$WORK"
[[ -s "$SOURCE_DIR/src/Makefile" ]] || {
  echo "ERROR: pinned wimboot source archive has an unexpected layout." >&2
  exit 1
}
make -j2 -C "$SOURCE_DIR/src" wimboot.x86_64.efi
install -m 0644 "$SOURCE_DIR/src/wimboot.x86_64.efi" "$WORK/wimboot"
[[ "$(od -An -tx1 -N2 "$WORK/wimboot" | tr -d ' \n')" == "4d5a" ]] || {
  echo "ERROR: built wimboot image is not a PE/COFF executable." >&2
  exit 1
}
[[ "$(wc -c < "$WORK/wimboot")" -gt 4096 ]] || {
  echo "ERROR: built wimboot image is unexpectedly small." >&2
  exit 1
}
BINARY_SHA256="$(sha256sum "$WORK/wimboot" | cut -d ' ' -f 1)"
install -m 0644 "$WORK/wimboot" "$OUT/wimboot"
install -m 0644 "$WORK/wimboot" "$UEFI_TOOLS/wimboot"
install -m 0644 "$WORK/wimboot" "$BIOS_TOOLS/wimboot"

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
