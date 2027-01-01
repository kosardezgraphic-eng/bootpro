# BootPro

BootPro is an independent multiboot USB project for Windows 10/11 installation media. It does not use or depend on Ventoy.

> **Development status: preview, not a finished installer.** The desktop application can inspect Windows ISO files and stage their Windows PE boot inputs onto an already-mounted FAT32 USB partition. The complete boot handoff, Windows Setup source access, and blank-USB writer are still under development.

## Current desktop capabilities

- Bilingual Persian/English PySide6 interface.
- Recursive ISO discovery and read-only Windows ISO structure inspection using ISO-9660, Joliet, and UDF namespaces.
- Read-only removable USB disk and mounted partition discovery on Windows and Linux.
- Non-destructive UEFI boot-file updater that revalidates the selected USB partition and preserves ISO/user data.
- Only mounted FAT32 partitions on OS-identified USB devices are offered as boot-payload destinations.
- After confirmation, BootPro extracts four files from the selected ISO (including UDF-only paths) to a content-addressed folder on FAT32:
  - ISO root: bootmgr
  - boot/BCD
  - boot/boot.sdi
  - sources/boot.wim
- The source ISO is opened read-only and remains unchanged.
- Existing payload folders are never overwritten.
- BootPro generates a local iPXE menu for UEFI and a Legacy BIOS GRUB menu. Existing user-authored menu files are not overwritten.

The staging operation writes files only to the already-mounted FAT32 partition selected in the UI. It does not format, partition, mount, convert, or erase a disk.

## Intended USB layout

The final USB layout is an MBR disk with two primary partitions:

| Partition | Filesystem | Purpose |
|---|---|---|
| 1 | FAT32, active, label BOOTPRO | GRUB2, iPXE EFI, wimboot, generated menus, Windows PE boot files |
| 2 | NTFS, label BOOTDATA | Original Windows ISO files under ISO/ |

FAT32 is used for firmware-readable boot files. NTFS stores the original ISO files, including files that exceed FAT32's 4 GiB single-file limit.

See [USB layout and safety requirements](docs/usb-layout.md).

## Planned Windows boot chain

- **UEFI x64:** GRUB2 → local iPXE EFI → BootPro/bootpro.ipxe → wimboot → Windows PE.
- **Legacy BIOS:** GRUB2 BIOS → linux16 + initrd16 newc: → wimboot → Windows PE.

The iPXE source is pinned to commit 12798ec29aa8a64d8675c4378b99f5fe28447afb (v2.0.0). wimboot v2.9.0 is fetched only after its binary SHA-256 is verified. Matching source archives and license provenance are collected for distribution compliance.

These are implementation paths, not yet a verified Windows boot feature. CI runs disposable OVMF and SeaBIOS smoke tests for the GRUB menu and an OVMF GRUB-to-iPXE local-file handoff test. These do not boot official Windows 10/11 ISOs and do not prove Windows Setup. Physical USB tests remain manual.

See:
- [Windows ISO staging](docs/windows-iso-staging.md)
- [Windows boot backend design and limitations](docs/windows-boot-backend.md)
- [Third-party boot components and licensing](docs/third-party-boot-components.md)

## Windows Setup source access is still unresolved

Starting WinPE is not sufficient to install Windows. Windows Setup must also read the complete installation source from the original ISO on NTFS.

The preferred native candidate is a BootPro-specific copy of boot.wim with the matching WinPE PowerShell and StorageWMI optional components, allowing WinPE to use Mount-DiskImage on the original ISO. This requires matching Windows ADK/WinPE packages and must be tested. The alternative is to create an expanded setup-source directory on NTFS while retaining the original ISO. Neither approach is claimed to work yet.

## Experimental Windows Setup launcher

The repository includes an experimental WinPE customization script
(`scripts/patch-winpe.ps1`) and a WinPE menu/ISO launcher
(`scripts/winpe-startup.ps1`). The prototype copies the source `boot.wim`,
adds matching ADK WinPE optional components to the copy, looks for ISO files
under `BOOTDATA:\\ISO`, mounts a selected ISO read-only, and starts its
`setup.exe`.

The same customized x64 WinPE image is intended for both UEFI and Legacy BIOS
wimboot paths; only the firmware-specific boot handoff differs. The PowerShell
Storage prototype uses matching Windows ADK/WinPE optional components and
mounts the selected ISO read-only. It requires the matching ADK/WinPE add-on
and language packages and is not yet validated against real Windows 10/11
installation media. Do not treat it as a supported installation path until
the end-to-end Windows Setup flow is tested. See
[Shared WinPE design and validation](docs/shared-winpe-design.md) and
[Windows boot backend status](docs/windows-boot-backend.md).

## GPT, MBR, and firmware behavior

The motherboard firmware determines whether the USB starts in UEFI or Legacy BIOS mode. GRUB cannot switch a running machine between these modes.

- For the supported Windows 11 installation path, boot the USB through its **UEFI** entry and use a **GPT** target disk.
- Legacy BIOS + MBR is available only on hardware that supports Legacy/CSM. It is not an officially supported Windows 11 configuration.
- If Windows Setup reports a firmware/partition-style mismatch, restart and choose the other USB firmware entry where supported.
- BootPro does not convert or repartition the target disk.

Secure Boot is unsupported in v1. BootPro will not bypass TPM, Secure Boot, or Windows 11 hardware requirements.

## Safety requirements

The boot and staging environment must never modify internal disks. The production USB writer is not implemented yet.

Before any future blank-USB preparation, the writer must:
1. Enumerate only removable USB devices using OS-level bus/removable metadata.
2. Exclude the system/boot disk and devices containing system volumes.
3. Display exact model, stable device identifier, capacity, and current partitions.
4. Require two separate confirmations, with the second requiring an exact erase phrase containing the selected device identifier.
5. Re-enumerate and revalidate the same device immediately before writing.
6. Write only to that confirmed USB device.
7. Verify the partition table, filesystems, labels, boot files, and hashes after writing.

No DiskPart clean, format, convert, bcdboot, or equivalent target-disk operation is part of the current staging/boot code. Windows Setup has its own disk tools; BootPro cannot prevent a user from manually changing disks inside Windows Setup, but BootPro itself will not initiate such operations.

## CI and manual validation

GitHub Actions builds Windows and Linux desktop packages, compiles GRUB UEFI/BIOS and iPXE, verifies wimboot, runs application/source tests, and performs disposable QEMU firmware smoke tests. The QEMU tests do not include official Windows ISO images; the full Windows Setup chain remains unverified.

QEMU results, when run manually, are not physical-hardware validation. No official Windows 10/11 installation ISO has yet been booted through the complete BootPro chain, and no physical USB/motherboard tests have been completed.

A tag such as v0.1.0-preview.1 can trigger a **draft prerelease** only after all required build jobs pass. The preview artifacts are engineering outputs, not a finished multiboot USB installer. The current updater only replaces three UEFI boot files; it does not create/format a USB or update BIOS MBR. Do not use them to install Windows.

See [preview release procedure](docs/release-preview.md).

## Run from source

- Python 3.10+
- python -m venv .venv
- Activate the environment
- pip install -e .
- bootpro

## Build

GitHub Actions builds Windows and Linux desktop artifacts. Bootloader binaries are built/fetched separately with pinned versions and source/license provenance. A stable release is blocked until the full Windows installation flow, final USB writer/updater, licensing package, and physical-device tests pass.
