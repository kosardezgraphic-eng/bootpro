#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
OUT="${1:-$ROOT/build/uefi}"
GRUB_MODULE_DIR="${GRUB_MODULE_DIR:-/usr/lib/grub/x86_64-efi}"

command -v grub-mkstandalone >/dev/null || {
  echo "ERROR: grub-mkstandalone is required (install grub-efi-amd64-bin)." >&2
  exit 1
}
command -v grub-file >/dev/null || {
  echo "ERROR: grub-file is required (install grub-common)." >&2
  exit 1
}
[[ -d "$GRUB_MODULE_DIR" ]] || {
  echo "ERROR: GRUB EFI module directory not found: $GRUB_MODULE_DIR" >&2
  exit 1
}

EFI_DIR="$OUT/EFI/BOOT"
mkdir -p "$EFI_DIR"
grub-mkstandalone \
  --directory="$GRUB_MODULE_DIR" \
  --format=x86_64-efi \
  --output="$EFI_DIR/BOOTX64.EFI" \
  --modules="normal configfile echo test sleep halt reboot serial terminal part_msdos fat ntfs udf iso9660 loopback search search_fs_file chain efifwsetup" \
  "boot/grub/grub.cfg=$ROOT/boot/uefi/grub.cfg"

grub-file --is-x86_64-efi "$EFI_DIR/BOOTX64.EFI"
printf '%s\n' "BootPro UEFI x64 stage 1" > "$OUT/BOOTPRO-STAGE1.txt"
echo "UEFI application built and validated: $EFI_DIR/BOOTX64.EFI"
