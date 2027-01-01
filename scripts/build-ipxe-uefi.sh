#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
WORK="${WORK_DIR:-$ROOT/build/deps}"
OUT="${OUT_DIR:-$ROOT/build/ipxe}"
IPXE_COMMIT="12798ec29aa8a64d8675c4378b99f5fe28447afb"
IPXE_DIR="$WORK/ipxe"

for tool in git make gcc perl; do
  command -v "$tool" >/dev/null || {
    echo "ERROR: required iPXE build tool missing: $tool" >&2
    exit 1
  }
done

mkdir -p "$WORK" "$OUT"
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

make -C "$IPXE_DIR/src" bin-x86_64-efi/ipxe.efi \
  EMBED="$ROOT/boot/uefi/ipxe-bootstrap.ipxe"

install -m 0644 "$IPXE_DIR/src/bin-x86_64-efi/ipxe.efi" "$OUT/BOOTX64.EFI"
make -C "$IPXE_DIR/src" bin-x86_64-efi/ipxe.efi.licence > "$OUT/BUILD-LICENCE.txt"
git -C "$IPXE_DIR" archive --format=tar.gz --prefix="ipxe-2.0.0/" "$IPXE_COMMIT" > "$OUT/ipxe-2.0.0-source.tar.gz"
printf '%s\n' "iPXE source commit: $IPXE_COMMIT" > "$OUT/BUILD-INFO.txt"
echo "Built local-file-test iPXE EFI application: $OUT/BOOTX64.EFI"
