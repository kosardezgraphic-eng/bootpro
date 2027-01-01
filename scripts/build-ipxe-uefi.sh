#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
WORK="${WORK_DIR:-$ROOT/build/deps}"
OUT="${OUT_DIR:-$ROOT/build/ipxe}"
USB_TOOLS="$ROOT/build/uefi/BootPro/Tools"
IPXE_COMMIT="12798ec29aa8a64d8675c4378b99f5fe28447afb"
IPXE_DIR="$WORK/ipxe"
EMBED_SCRIPT="$ROOT/boot/uefi/ipxe-bootstrap.ipxe"

for tool in git make gcc perl; do
  command -v "$tool" >/dev/null || {
    echo "ERROR: required iPXE build tool missing: $tool" >&2
    exit 1
  }
done

[[ -s "$EMBED_SCRIPT" ]] || {
  echo "ERROR: embedded iPXE bootstrap script is missing." >&2
  exit 1
}

mkdir -p "$WORK" "$OUT" "$USB_TOOLS"
if [[ ! -d "$IPXE_DIR/.git" ]]; then
  git clone --filter=blob:none https://github.com/ipxe/ipxe.git "$IPXE_DIR"
fi
git -C "$IPXE_DIR" fetch --depth 1 origin "$IPXE_COMMIT"
git -C "$IPXE_DIR" checkout --detach "$IPXE_COMMIT"

mkdir -p "$IPXE_DIR/src/config/local"
cat > "$IPXE_DIR/src/config/local/console.h" <<'EOF'
FILE_LICENCE ( GPL2_OR_LATER );
#define CONSOLE_SERIAL
EOF

if ! grep -Eq '^[[:space:]]*#define[[:space:]]+DOWNLOAD_PROTO_FILE' "$IPXE_DIR/src/config/general.h"; then
  echo "ERROR: pinned iPXE source does not enable DOWNLOAD_PROTO_FILE for EFI." >&2
  exit 1
fi

# Build the binary and run iPXE's licence audit in the same make invocation.
# The audit relies on the target dependency graph populated for the binary.
make -j2 -C "$IPXE_DIR/src" \
  bin-x86_64-efi/snp.efi \
  bin-x86_64-efi/snp.efi.licence \
  EMBED="$EMBED_SCRIPT" > "$OUT/BUILD-LICENCE.txt" 2>&1 || {
    tail -n 80 "$OUT/BUILD-LICENCE.txt" >&2 || true
    echo "ERROR: iPXE build or per-binary licence audit failed." >&2
    exit 1
  }

install -m 0644 "$IPXE_DIR/src/bin-x86_64-efi/snp.efi" "$OUT/BOOTX64.EFI"
install -m 0644 "$IPXE_DIR/src/bin-x86_64-efi/snp.efi" "$USB_TOOLS/ipxe.efi"
install -m 0644 "$IPXE_DIR/src/config/local/console.h" "$OUT/LOCAL-CONSOLE-CONFIG.h"
git -C "$IPXE_DIR" archive --format=tar.gz --prefix="ipxe-2.0.0/" "$IPXE_COMMIT" > "$OUT/ipxe-2.0.0-source.tar.gz"
printf '%s\n' \
  "iPXE source commit: $IPXE_COMMIT" \
  "Build target: bin-x86_64-efi/snp.efi (UEFI firmware SNP/NII network interfaces only; no bundled PCI NIC drivers)" \
  "Embedded script: boot/uefi/ipxe-bootstrap.ipxe" \
  "Local console config: LOCAL-CONSOLE-CONFIG.h" \
  "The iPXE per-binary licence audit passed; see BUILD-LICENCE.txt." \
  > "$OUT/BUILD-INFO.txt"
echo "Built iPXE UEFI SNP EFI application and passed its per-binary licence audit: $OUT/BOOTX64.EFI"
echo "Installed USB-local iPXE loader: $USB_TOOLS/ipxe.efi"
