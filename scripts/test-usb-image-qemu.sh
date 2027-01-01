#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "\${BASH_SOURCE[0]}")/.." && pwd)"
WORK="$(mktemp -d)"
IMAGE="$WORK/bootpro-usb-smoke.img"
MOUNT="$WORK/boot"
LOOP=""
BIOS_LOG="$WORK/bios.log"
UEFI_LOG="$WORK/uefi.log"
trap 'if [[ -n "$LOOP" ]]; then umount "$MOUNT" 2>/dev/null || true; losetup -d "$LOOP" 2>/dev/null || true; fi; rm -rf "$WORK"' EXIT

if [[ "$(id -u)" -ne 0 ]]; then
  echo "ERROR: run this smoke test as root; it writes only to a temporary image loop device." >&2
  exit 1
fi

for tool in sfdisk losetup mkfs.vfat mkfs.ntfs mount umount grub-install qemu-system-x86_64 timeout; do
  command -v "$tool" >/dev/null || {
    echo "ERROR: required USB-image smoke-test tool missing: $tool" >&2
    exit 1
  }
done

EFI_CODE=""
EFI_VARS_TEMPLATE=""
for candidate in /usr/share/OVMF/OVMF_CODE_4M.fd /usr/share/OVMF/OVMF_CODE.fd /usr/share/edk2/ovmf/OVMF_CODE.fd; do
  if [[ -f "$candidate" ]]; then EFI_CODE="$candidate"; break; fi
done
for candidate in /usr/share/OVMF/OVMF_VARS_4M.fd /usr/share/OVMF/OVMF_VARS.fd /usr/share/edk2/ovmf/OVMF_VARS.fd; do
  if [[ -f "$candidate" ]]; then EFI_VARS_TEMPLATE="$candidate"; break; fi
done
[[ -n "$EFI_CODE" && -n "$EFI_VARS_TEMPLATE" ]] || {
  echo "ERROR: OVMF CODE/VARS firmware files not found." >&2
  exit 1
}
[[ -s "$ROOT/build/uefi/EFI/BOOT/BOOTX64.EFI" ]] || {
  echo "ERROR: build the standalone UEFI GRUB application first." >&2
  exit 1
}

# A disposable 1 GiB disk image only. No physical disk path is accepted here.
truncate -s 1G "$IMAGE"
sfdisk "$IMAGE" <<'EOF'
label: dos
unit: sectors

start=2048,size=262144,type=c,bootable
start=264192,type=7
EOF

LOOP="$(losetup --find --show --partscan "$IMAGE")"
[[ "$LOOP" == /dev/loop* ]] || {
  echo "ERROR: refusing unexpected loop device: $LOOP" >&2
  exit 1
}
udevadm settle
P1="\${LOOP}p1"
P2="\${LOOP}p2"
[[ -b "$P1" && -b "$P2" ]] || {
  echo "ERROR: loop partition devices were not created." >&2
  exit 1
}

mkfs.vfat -F 32 -n BOOTPRO "$P1" >/dev/null
mkfs.ntfs -F -L BOOTDATA "$P2" >/dev/null
mkdir -p "$MOUNT"
mount "$P1" "$MOUNT"
mkdir -p "$MOUNT/EFI/BOOT" "$MOUNT/boot/grub"
install -m 0644 "$ROOT/build/uefi/EFI/BOOT/BOOTX64.EFI" "$MOUNT/EFI/BOOT/BOOTX64.EFI"
install -m 0644 "$ROOT/boot/bios/grub.cfg" "$MOUNT/boot/grub/grub.cfg"

grub-install \
  --target=i386-pc \
  --boot-directory="$MOUNT/boot" \
  --modules="normal configfile serial terminal part_msdos fat ntfs search search_fs_file linux16" \
  --recheck \
  --no-floppy \
  "$LOOP"
sync
umount "$MOUNT"
losetup -d "$LOOP"
LOOP=""

set +e
timeout 20s qemu-system-x86_64 \
  -machine pc \
  -cpu max \
  -m 1024 \
  -drive "if=none,id=bootusb,format=raw,file=$IMAGE" \
  -device usb-storage,drive=bootusb,bootindex=0 \
  -boot menu=off \
  -display none \
  -serial "file:$BIOS_LOG" \
  -monitor none \
  -no-reboot
BIOS_STATUS=$?
set -e
if ! grep -q "BOOTPRO_STAGE2_BIOS_OK" "$BIOS_LOG"; then
  echo "FAIL: MBR/Legacy BIOS USB image did not reach the BootPro GRUB marker."
  cat "$BIOS_LOG" 2>/dev/null || true
  exit 1
fi
echo "PASS: MBR USB image booted through SeaBIOS and GRUB."

VARS="$WORK/OVMF_VARS.fd"
cp "$EFI_VARS_TEMPLATE" "$VARS"
set +e
timeout 25s qemu-system-x86_64 \
  -machine q35 \
  -cpu max \
  -m 1024 \
  -drive "if=pflash,format=raw,readonly=on,file=$EFI_CODE" \
  -drive "if=pflash,format=raw,file=$VARS" \
  -drive "if=none,id=bootusb,format=raw,file=$IMAGE" \
  -device qemu-xhci \
  -device usb-storage,drive=bootusb,bootindex=0 \
  -boot menu=off \
  -display none \
  -serial "file:$UEFI_LOG" \
  -monitor none \
  -no-reboot
UEFI_STATUS=$?
set -e
if ! grep -q "BOOTPRO_STAGE1_UEFI_OK" "$UEFI_LOG"; then
  echo "FAIL: MBR/FAT32 USB image did not reach the BootPro UEFI GRUB marker."
  cat "$UEFI_LOG" 2>/dev/null || true
  exit 1
fi
echo "PASS: MBR USB image booted through OVMF and the EFI fallback path."

printf 'BIOS QEMU status: %s\nUEFI QEMU status: %s\n' "$BIOS_STATUS" "$UEFI_STATUS"
echo "PASS: disposable MBR + FAT32 + NTFS USB image smoke test complete."
