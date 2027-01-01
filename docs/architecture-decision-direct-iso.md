# Direct GRUB-to-wimboot ISO boot feasibility

## Decision

The proposed direct chain `GRUB2 -> UDF loopback ISO -> wimboot -> Windows Setup`
is not a supported handoff with the current upstream components. BootPro must
not claim this path works or remove the iPXE/wimboot staging architecture on
the basis of GRUB being able to read a UDF file.

## What GRUB can do

GRUB 2 provides a UDF filesystem module and a loopback disk device. BootPro's
standalone UEFI and BIOS GRUB builds now include `udf`, `iso9660`, and
`loopback` so GRUB can inspect a UDF/ISO9660 image stored on a readable
partition.

This only gives GRUB access to files while GRUB is running. GRUB's loopback
device is not a firmware block device and is not automatically exposed to a
chainloaded EFI application or to Windows Boot Manager.

## Why wimboot needs iPXE

Upstream wimboot is designed to receive a set of named images in the CPIO
archive prepared by iPXE. Its documented flow uses iPXE `imgfetch` and
`kernel wimboot`; the files must be named to match the Windows Boot Manager
expectations (notably `BCD`, `boot.sdi`, and `boot.wim`).

GRUB's `linux16/initrd16` interface is not a documented wimboot interface
for UEFI, and the UEFI chainloader cannot pass the GRUB loopback filesystem
to a second EFI application. Therefore the proposed direct GRUB-to-wimboot
handoff is rejected rather than implemented speculatively.

References:
- https://ipxe.org/wimboot
- https://ipxe.org/appnote/wimboot_architecture
- https://www.gnu.org/software/grub/manual/grub/grub.pdf
- https://unix.stackexchange.com/questions/549364/chainloading-an-efi-file-sitting-in-an-iso

## Current fallback architecture

- UEFI: GRUB on the FAT32 boot partition chainloads a local iPXE EFI binary.
  iPXE's UEFI `DOWNLOAD_PROTO_FILE` reads files exposed by the firmware's
  EFI filesystem protocol. BootPro keeps the four small WinPE boot inputs and
  wimboot on the FAT32 boot partition; iPXE passes those inputs to wimboot.
- Legacy BIOS: GRUB's `linux16` and `initrd16` pass the four staged inputs
  to wimboot. iPXE's local EFI filesystem protocol is not available in BIOS.
- The original ISO remains unchanged on NTFS. The WinPE installation-source
  access problem is a separate stage and is not solved by booting `boot.wim`.

## Important UDF distinction

The desktop ISO parser currently reads ISO-9660 primary volume descriptors.
That is a real parser limitation, but it does not prove that every official
Windows ISO lacks an ISO-9660 bridge. Hybrid Windows media may expose both
ISO-9660 and UDF structures. The parser must be tested against the exact
official Windows 10 and Windows 11 images before declaring them unsupported.
GRUB's UDF module does not automatically add UDF support to the Python parser.

## Validation boundary

The build pipeline verifies that GRUB, iPXE, and wimboot can be built and
assembled into the intended USB directory layout. This is not proof of
Windows Setup boot. The end-to-end gate remains OVMF + official Windows 10/11
ISO and SeaBIOS + official Windows 10/11 ISO tests. No physical USB or internal
disk is accessed by CI.
