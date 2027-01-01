#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
OUT="${1:-$ROOT/build/uefi}"
WORK="$(mktemp -d)"
trap 'rm -rf "$WORK"' EXIT

for tool in qemu-system-x86_64 mkfs.vfat mcopy mmd timeout; do
  command -v "$tool" >/dev/null || {
    echo "ERROR: required test tool missing: $tool" >&2
    exit 1
  }
done

EFI_CODE=""
for candidate in \
  /usr/share/OVMF/OVMF_CODE_4M.fd \
  /usr/share/OVMF/OVMF_CODE.fd \
  /usr/share/edk2/ovmf/OVMF_CODE.fd; do
  if [[ -f "$candidate" ]]; then EFI_CODE="$candidate"; break; fi
done
EFI_VARS_TEMPLATE=""
for candidate in \
  /usr/share/OVMF/OVMF_VARS_4M.fd \
  /usr/share/OVMF/OVMF_VARS.fd \
  /usr/share/edk2/ovmf/OVMF_VARS.fd; do
  if [[ -f "$candidate" ]]; then EFI_VARS_TEMPLATE="$candidate"; break; fi
done
[[ -n "$EFI_CODE" && -n "$EFI_VARS_TEMPLATE" ]] || {
  echo "ERROR: OVMF CODE/VARS firmware files not found." >&2
  exit 1
}
[[ -s "$OUT/EFI/BOOT/BOOTX64.EFI" ]] || {
  echo "ERROR: build the UEFI image before running this test." >&2
  exit 1
}

ESP="$WORK/bootpro-esp.img"
VARS="$WORK/OVMF_VARS.fd"
SERIAL_LOG="$WORK/qemu-serial.log"
truncate -s 64M "$ESP"
mkfs.vfat "$ESP" >/dev/null
mmd -i "$ESP" ::/EFI ::/EFI/BOOT
mcopy -i "$ESP" "$OUT/EFI/BOOT/BOOTX64.EFI" ::/EFI/BOOT/BOOTX64.EFI
cp "$EFI_VARS_TEMPLATE" "$VARS"

set +e
timeout 25s qemu-system-x86_64 \
  -machine q35 \
  -m 1024 \
  -drive if=pflash,format=raw,readonly=on,file="$EFI_CODE" \
  -drive if=pflash,format=raw,file="$VARS" \
  -drive if=none,id=bootusb,format=raw,file="$ESP" \
  -device qemu-xhci \
  -device usb-storage,drive=bootusb,bootindex=0 \
  -boot menu=off \
  -display none \
  -serial "file:$SERIAL_LOG" \
  -monitor none \
  -no-reboot
QEMU_STATUS=$?
set -e

if grep -q "BOOTPRO_STAGE1_UEFI_OK" "$SERIAL_LOG"; then
  echo "PASS: OVMF launched BootPro's fallback EFI application."
  exit 0
fi

echo "FAIL: BootPro marker was not observed in the QEMU serial log."
echo "QEMU exit status: $QEMU_STATUS"
echo "--- serial log ---"
cat "$SERIAL_LOG" 2>/dev/null || true
exit 1
