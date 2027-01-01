#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
OUT="${1:-$ROOT/build/bios}"
GRUB_PC_MODULE_DIR="${GRUB_PC_MODULE_DIR:-/usr/lib/grub/i386-pc}"

command -v grub-mkrescue >/dev/null || {
  echo "ERROR: grub-mkrescue is required (install grub-common, grub-pc-bin and xorriso)." >&2
  exit 1
}
command -v xorriso >/dev/null || {
  echo "ERROR: xorriso is required." >&2
  exit 1
}
[[ -d "$GRUB_PC_MODULE_DIR" ]] || {
  echo "ERROR: GRUB BIOS module directory not found: $GRUB_PC_MODULE_DIR" >&2
  exit 1
}

ISO_ROOT="$OUT/iso-root"
mkdir -p "$ISO_ROOT/boot/grub"
cp "$ROOT/boot/bios/grub.cfg" "$ISO_ROOT/boot/grub/grub.cfg"

grub-mkrescue \
  --directory="$GRUB_PC_MODULE_DIR" \
  --modules="normal configfile echo test sleep halt reboot serial terminal part_msdos fat ntfs udf iso9660 loopback search search_fs_file linux16" \
  --output="$OUT/BootPro-BIOS-Stage2.iso" \
  "$ISO_ROOT"

[[ -s "$OUT/BootPro-BIOS-Stage2.iso" ]] || {
  echo "ERROR: BIOS ISO was not created." >&2
  exit 1
}
printf '%s\n' "BootPro Legacy BIOS stage 2 (SeaBIOS validation image)" > "$OUT/BOOTPRO-BIOS-STAGE2.txt"
echo "BIOS validation ISO built: $OUT/BootPro-BIOS-Stage2.iso"
