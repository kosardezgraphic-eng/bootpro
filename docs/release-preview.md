# BootPro preview release procedure

## What the preview contains

The tag workflow attaches separately labeled engineering artifacts:

- BootPro-Windows-x64.zip: PyInstaller desktop ISO manager for Windows.
- BootPro-Linux-x64.tar.gz: PyInstaller desktop ISO manager for Linux.
- BootPro-UEFI-x64-Stage1: standalone UEFI GRUB validation payload.
- BootPro-Legacy-BIOS-Stage2: GRUB BIOS El Torito validation ISO and marker.
- BootPro-iPXE-UEFI-Local-File-Test: experimental iPXE EFI binary and exact source/license report used by the local-file QEMU test.
- BootPro-wimboot-2.9.0: SHA-256-verified wimboot binary, matching source archive, and build provenance.

These are engineering preview assets, not a finished multiboot USB product. The desktop manager can inspect Windows ISO files and stage Windows PE boot inputs onto an existing mounted FAT32 USB partition. It does not prepare a blank USB. The complete Windows boot handoff, WinPE access to installation sources on NTFS, and Windows Setup launch are not yet validated.

## Publish a draft release page

After CI for the exact commit is green, create and push a preview tag using the following commands:

    git fetch origin
    git checkout feature/bootpro-cross-platform-installer
    git pull --ff-only
    git tag -a v0.1.0-preview.1 -m "BootPro 0.1.0 preview 1"
    git push origin v0.1.0-preview.1

The tag-triggered workflow waits for application packaging, UEFI/OVMF, BIOS/SeaBIOS, iPXE local-file, and disposable MBR USB-image QEMU jobs. If every required job succeeds, it creates a **draft prerelease** on GitHub and attaches the artifact groups. Review the generated notes and files before publishing. Do not mark this preview as a stable release.

## Validation boundary

- QEMU + OVMF validates the standalone UEFI GRUB start and the iPXE local FAT32-file test.
- QEMU + SeaBIOS validates the Legacy BIOS GRUB start.
- The disposable USB-image job tests an MBR disk image with FAT32 and NTFS partitions as virtual USB storage under SeaBIOS and OVMF.
- None of these tests boots a real Windows 10/11 installation ISO through WinPE and Windows Setup.
- None of these tests writes to a physical USB or internal disk.
- No physical motherboard/USB acceptance test is represented by these CI results.

## Required work before a stable release

1. Pass iPXE UEFI local file access and full wimboot handoff tests using a real Windows boot.wim.
2. Complete and validate the Legacy BIOS GRUB linux16/initrd16 wimboot path with real Windows media.
3. Implement WinPE access to the unchanged ISO on NTFS, preferably via a tested WinPE PowerShell + StorageWMI Mount-DiskImage path or another supported method.
4. Launch Windows Setup successfully from WinPE for supported Windows 10/11 media.
5. Build the final MBR USB layout with FAT32 boot and NTFS data partitions; validate removable-media boot in BIOS and UEFI.
6. Implement the blank-USB writer with strict USB identity checks and two explicit confirmations.
7. Implement in-place BootPro updates that preserve ISO files and user data.
8. Complete GRUB/iPXE/wimboot license compliance, physical-hardware tests, and a support matrix. Secure Boot remains unsupported until separately validated.
