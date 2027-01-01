#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
OUT="${1:-$ROOT/build/bios}"
WORK="$(mktemp -d)"
trap 'rm -rf "$WORK"' EXIT

for tool in qemu-system-x86_64 timeout; do
  command -v "$tool" >/dev/null || {
    echo "ERROR: required test tool missing: $tool" >&2
    exit 1
  }
done

ISO="$OUT/BootPro-BIOS-Stage2.iso"
[[ -s "$ISO" ]] || {
  echo "ERROR: build the BIOS image before running this test." >&2
  exit 1
}
SERIAL_LOG="$WORK/qemu-serial.log"

set +e
timeout 25s qemu-system-x86_64 \
  -machine pc \
  -m 512 \
  -cdrom "$ISO" \
  -boot d \
  -display none \
  -serial "file:$SERIAL_LOG" \
  -monitor none \
  -no-reboot
QEMU_STATUS=$?
set -e

if grep -q "BOOTPRO_STAGE2_BIOS_OK" "$SERIAL_LOG"; then
  echo "PASS: SeaBIOS launched BootPro's Legacy BIOS GRUB menu."
  exit 0
fi

echo "FAIL: BootPro BIOS marker was not observed in the QEMU serial log."
echo "QEMU exit status: $QEMU_STATUS"
echo "--- serial log ---"
cat "$SERIAL_LOG" 2>/dev/null || true
exit 1
