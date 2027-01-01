# Manual Windows ISO boot validation with QEMU

## Current validation boundary

CI currently performs disposable GRUB smoke tests:
- OVMF: GRUB UEFI starts from a temporary FAT image.
- SeaBIOS: GRUB BIOS starts from a temporary validation image.
- The separate OVMF iPXE test checks the GRUB → iPXE EFI → local FAT file path.

These tests do not contain Windows installation media. They do not prove that
wimboot starts WinPE or that Windows Setup can read its installation source.

At the time this guide was written, no official Windows 10 or Windows 11 ISO
was available to the CI run. The final USB writer and WinPE source-mount
method are also not complete. Therefore the full Windows ISO QEMU test has not
been executed and cannot yet be reported as passed.

## Required inputs

Use only official Microsoft x64 installation ISOs:
- Windows 10 x64 ISO.
- Windows 11 x64 ISO.

Record the SHA-256 of each file on the technician PC and compare it with the
value published by the download source when available. Do not use modified,
repacked, or third-party Windows images.

Build the current boot artifacts and obtain:
- `EFI/BOOT/BOOTX64.EFI` (BootPro GRUB UEFI loader).
- `BootPro/Tools/ipxe.efi`.
- `BootPro/Tools/wimboot`.
- Matching source/license files from the build artifacts.

Prepare a disposable raw image with the planned MBR layout:
- Partition 1: FAT32, label `BOOTPRO`, containing the boot artifacts and the
  four boot files staged by BootPro.
- Partition 2: NTFS, label `BOOTDATA`, containing the unmodified ISO under
  `/ISO/`.

Do not use a physical USB device or internal disk for this test. Use a newly
created sparse image file only. The current USB writer is not complete, so
manual image preparation must be done only by an experienced tester using
loop devices attached to that disposable image.

## UEFI / OVMF command

On a Linux host with QEMU and OVMF installed, copy the OVMF variable template
to a temporary writable file first. Replace the image and firmware paths:

```bash
cp /usr/share/OVMF/OVMF_VARS_4M.fd /tmp/bootpro-OVMF_VARS.fd

qemu-system-x86_64 \
  -machine q35 -m 4096 \
  -drive if=pflash,format=raw,readonly=on,file=/usr/share/OVMF/OVMF_CODE_4M.fd \
  -drive if=pflash,format=raw,file=/tmp/bootpro-OVMF_VARS.fd \
  -drive if=none,id=bootusb,format=raw,file=/path/to/disposable-bootpro.img \
  -device qemu-xhci \
  -device usb-storage,drive=bootusb,bootindex=0 \
  -boot menu=off -display gtk -serial stdio
```

Expected manual observations:
1. OVMF starts the USB image through its UEFI entry.
2. BootPro GRUB identifies the mode as UEFI.
3. The Windows ISO appears in the BootPro menu after its boot files have been
   staged.
4. Selecting the UEFI/GPT path enters wimboot and then WinPE/Windows Setup.
5. No internal disk is changed by BootPro.

## Legacy BIOS / SeaBIOS command

Use the same disposable image, with the BIOS GRUB boot code installed to that
image only. Do not substitute a physical device:

```bash
qemu-system-x86_64 \
  -machine pc -m 4096 \
  -drive if=none,id=bootusb,format=raw,file=/path/to/disposable-bootpro.img \
  -device usb-ehci,id=ehci \
  -device usb-storage,drive=bootusb,bootindex=0 \
  -boot menu=off -display gtk -serial stdio
```

Expected manual observations:
1. SeaBIOS starts the image through its Legacy BIOS boot path.
2. BootPro GRUB identifies the mode as Legacy BIOS.
3. The Windows ISO appears in the BootPro menu after staging.
4. Selecting MBR/Legacy enters the BIOS wimboot path and WinPE.
5. Windows 11 must display the unsupported Legacy/MBR warning; do not bypass
   Windows 11 hardware or firmware requirements.

## Test matrix and result recording

Repeat for both Windows 10 and Windows 11 ISOs:

| ISO | OVMF UEFI | SeaBIOS Legacy | WinPE reached | Setup source readable |
|---|---|---|---|---|
| Windows 10 x64 | Not run | Not run | Not run | Not run |
| Windows 11 x64 | Not run | Not run | Not run | Not run |

For each run, record the ISO SHA-256, BootPro commit, QEMU version, OVMF/SeaBIOS
package version, exact firmware mode, screenshot of the first Windows Setup
screen, and any wimboot/GRUB error text.

A WinPE boot alone does not prove that Setup can read the original ISO on
BOOTDATA. That final check is blocked until the source-access method in
`docs/winpe-source-access-options.md` is selected and implemented.

## Safety

- QEMU must attach only the disposable image file created for this test.
- Never pass `/dev/sdX`, a physical USB path, or an internal disk to QEMU.
- Do not run `diskpart clean`, `format`, `convert`, `bcdboot`, or any
  target-disk modification command in the BootPro boot environment.
- Do not disable driver-signature enforcement or bypass TPM/Secure Boot checks.
- Physical USB validation is a separate test and requires explicit owner approval.
