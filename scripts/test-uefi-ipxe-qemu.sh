#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
OUT="${1:-$ROOT/build/uefi}"
WORK="$(mktemp -d)"
trap 'rm -rf "$WORK"' EXIT

for tool in qemu-system-x86_64 mkfs.vfat mcopy mmd timeout grub-mkstandalone sed; do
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
  echo "ERROR: GRUB UEFI loader is missing; build it first." >&2
  exit 1
}
[[ -s "$OUT/BootPro/Tools/ipxe.efi" ]] || {
  echo "ERROR: staged iPXE EFI loader is missing; build it first." >&2
  exit 1
}

# Build a test-only GRUB EFI binary with automatic menu selection. The
# production menu remains interactive (timeout=-1); CI must not wait for input.
GRUB_MODULE_DIR="${GRUB_MODULE_DIR:-/usr/lib/grub/x86_64-efi}"
sed -e 's/^set default=0$/set default=1/' -e 's/^set timeout=-1$/set timeout=3/' \
  "$ROOT/boot/uefi/grub.cfg" > "$WORK/grub-test.cfg"
grub-mkstandalone \
  --directory="$GRUB_MODULE_DIR" \
  --format=x86_64-efi \
  --output="$WORK/BOOTX64.EFI" \
  --modules="normal configfile echo test sleep halt reboot serial terminal part_msdos fat ntfs udf iso9660 loopback search search_fs_file chain efifwsetup" \
  "boot/grub/grub.cfg=$WORK/grub-test.cfg"

ESP="$WORK/bootpro-esp.img"
VARS="$WORK/OVMF_VARS.fd"
SERIAL_LOG="$WORK/qemu-serial.log"
truncate -s 96M "$ESP"
mkfs.vfat "$ESP" >/dev/null
mmd -i "$ESP" ::/EFI ::/EFI/BOOT ::/BootPro ::/BootPro/Tools
mcopy -i "$ESP" "$WORK/BOOTX64.EFI" ::/EFI/BOOT/BOOTX64.EFI
mcopy -i "$ESP" "$OUT/BootPro/Tools/ipxe.efi" ::/BootPro/Tools/ipxe.efi
printf '%s\n' 'BOOTPRO_LOCAL_FILE_TEST_PAYLOAD' > "$WORK/local-test.txt"
mcopy -i "$ESP" "$WORK/local-test.txt" ::/BootPro/local-test.txt

cat > "$WORK/bootpro.ipxe" <<'IPXE'
#!ipxe
echo BOOTPRO_IPXE_LOCAL_MENU_OK
imgfetch --name local-test file:/BootPro/local-test.txt || goto failed
imgstat
echo BOOTPRO_IPXE_LOCAL_FILE_OK
shell
:failed
echo BOOTPRO_IPXE_LOCAL_FILE_FAILED
shell
IPXE
mcopy -i "$ESP" "$WORK/bootpro.ipxe" ::/BootPro/bootpro.ipxe
cp "$EFI_VARS_TEMPLATE" "$VARS"

set +e
timeout 35s qemu-system-x86_64 \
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

if grep -q "BOOTPRO_IPXE_LOCAL_MENU_OK" "$SERIAL_LOG" \
  && grep -q "BOOTPRO_IPXE_LOCAL_FILE_OK" "$SERIAL_LOG"; then
  echo "PASS: OVMF -> GRUB -> iPXE -> EFI local file read succeeded."
  echo "This is a boot-chain smoke test only; no Windows ISO or Setup was booted."
  exit 0
fi

echo "FAIL: iPXE local file markers were not both observed."
echo "QEMU exit status: $QEMU_STATUS"
echo "--- serial log ---"
cat "$SERIAL_LOG" 2>/dev/null || true
exit 1
