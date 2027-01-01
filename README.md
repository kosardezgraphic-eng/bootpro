# BootPro

Cross-platform multiboot USB project for Windows and Linux.

> **Development status:** early foundation / preview. This branch provides a bilingual desktop shell, ISO discovery, read-only removable-device inventory and starter GRUB menu generation. It is not yet a production-ready multiboot USB builder.


## Native Windows ISO boot-payload staging

BootPro no longer requires Ventoy for the new native staging workflow. The
desktop manager can identify mounted USB partitions using read-only system
queries, show the disk and partition identity, and copy the Windows PE boot
inputs to a selected FAT32 partition. It does not format or partition USB
devices.

The staging operation copies `bootmgr`, `boot/BCD`, `boot/boot.sdi`, and
`sources/boot.wim` into a content-addressed folder under
`BootPro/Images/<ISO-SHA256-prefix>/`. The source ISO remains unchanged.
Only mounted FAT32 partitions on devices identified by the OS as USB are
offered in the application.

**This is an intermediate capability, not a finished Windows installer.**
The GRUB → wimboot handoff still needs separate BIOS/UEFI implementation and
testing. WinPE must also be able to locate the original installation files
on the NTFS data partition before Setup can be launched. See
[`docs/windows-iso-staging.md`](docs/windows-iso-staging.md).

No operation in the current staging code formats, partitions, converts, or
writes to an internal disk. The final USB installer and updater are not
available yet.

## Windows ISO boot behavior and firmware mode

This preview does not boot Windows Setup from BootPro's own GRUB menu. The currently usable Windows installation route is the **existing Ventoy USB compatibility** described below; Ventoy supplies the actual ISO boot engine.

The motherboard firmware determines the boot mode:
- **UEFI / GPT:** start the USB through its UEFI boot entry. This is the supported Windows 11 installation path.
- **Legacy / MBR:** start the USB through Legacy/CSM only where the hardware supports it. Legacy/MBR is not an officially supported Windows 11 installation configuration.

If Windows Setup reports a firmware/partition-style mismatch, restart and choose the appropriate USB firmware entry where supported. BootPro will not convert, repartition, format, or erase the target disk.

**Important:** GRUB cannot switch a machine from UEFI to Legacy BIOS, or vice versa. On UEFI systems, the GRUB `fwsetup` entry can request entry to firmware settings when supported; the user may still need to change the boot configuration and select the USB again.

## Existing Ventoy USB compatibility

If a USB already has Ventoy installed and its data partition is mounted, BootPro can detect the existing `Ventoy` data volume and copy selected ISO files to it. Copying requires an explicit confirmation, never overwrites an existing file (a numbered filename is chosen instead), verifies the copied bytes with SHA-256, and uses a temporary non-ISO filename until the copy is complete. It does not install, update, or bundle Ventoy and does not format or repartition the USB. The actual boot menu and Windows ISO boot in this compatibility mode are provided by the already-installed Ventoy runtime.

### Using this compatibility mode

1. Connect a USB that already has a working Ventoy installation and ensure its data partition is mounted by Windows or Linux.
2. In BootPro, select the folder containing your ISO files and scan it.
3. Select the ISO and the detected Ventoy data partition, then confirm **Copy selected ISO to Ventoy**.
4. Reboot and choose the USB in the firmware boot menu. Select its **UEFI** entry for a UEFI/GPT Windows installation, or its Legacy/CSM entry only where that mode is supported.
5. Select the Windows ISO in Ventoy's own menu. If the normal mode fails with an official Windows ISO, press **W** in Ventoy's menu to use WIMBOOT as a fallback; Ventoy documents this mode for official Windows ISO files and some WinPE images.

BootPro does not change the target disk's partition table. If Windows Setup reports a GPT/MBR mismatch, the user must decide how to proceed; BootPro will not convert the target disk.

BootPro does not currently prepare a new bootable USB from a blank drive. That would require a separately designed and explicitly authorized installation flow; this project does not silently initialize or erase drives.

## Current implementation status

- Bilingual PySide6 desktop shell.
- Recursive ISO discovery.
- Read-only Windows ISO structure inspection (BOOTMGR, BOOT/BCD, SOURCES/BOOT.WIM, x64 UEFI boot file and El Torito boot catalog), with optional SHA-256 reporting.
- Read-only USB inventory on Windows and Linux.
- GRUB menu reports whether it was started as UEFI or Legacy BIOS.
- On UEFI, the GRUB menu exposes a firmware-settings action (`fwsetup`) where supported.
- The desktop manager no longer presents MBR/GPT as a USB partitioning choice.

## Not implemented yet

- Real Windows ISO boot/chainloading. BootPro deliberately does not present a Windows ISO as bootable while the backend is missing. Generic GRUB loopback does not reliably boot arbitrary Windows installer ISOs. A dedicated, tested Windows boot backend is still required.
- A true in-installer "return to BootPro and retry" integration.
- Installing Ventoy or another bootloader onto a blank USB; the existing-Ventoy compatibility path only copies ISO files after confirmation.
- Secure Boot signing and physical-hardware validation.

The Windows backend design gate, licensing constraints, non-destructive requirements and acceptance tests are documented in [docs/windows-boot-backend.md](docs/windows-boot-backend.md). The ISO inspector is a structural preflight only; it is not a bootability guarantee.

## Safety

BootPro in this preview does not erase, format, repartition, or convert any disk. It does not run DiskPart `clean`, `format`, or `convert` commands. Disk inventory is read-only.

Windows 11's supported installation path is UEFI + GPT. Legacy BIOS + MBR is not an officially supported Windows 11 installation configuration.

## Run from source

- Python 3.10+
- `python -m venv .venv`
- Activate the environment
- `pip install -e .`
- `bootpro`

## Build

GitHub Actions builds Windows and Linux desktop artifacts on pushes and tags. These are preview manager builds; they have not been validated as standalone bootable USB installers or tested on physical hardware.


## UEFI x64 stage 1 (in development)

The independent UEFI boot path is being developed separately from the desktop manager. The current stage-one build recipe creates a standalone GRUB2 EFI application at `EFI/BOOT/BOOTX64.EFI` and validates its removable-media fallback path with QEMU + OVMF. It is not yet a Windows ISO boot implementation.

See [UEFI stage 1 build and test instructions](docs/uefi-stage1.md). Secure Boot is not supported in this first-stage build and must be disabled for physical testing. Legacy BIOS support is a later stage. No target-disk or USB partition-writing code is part of this stage.

## Legacy BIOS stage 2 (in development)

The independent Legacy BIOS path now has a GRUB2 BIOS validation build. CI builds an El Torito BIOS image and boots it with QEMU + SeaBIOS. This proves the BIOS GRUB path only; it is not yet a raw USB image with an installed MBR, and it does not boot Windows ISO files.

See [Legacy BIOS stage 2 build and test instructions](docs/bios-stage2.md). The QEMU test uses only the generated ISO and a temporary log; it does not attach or write to host disks or USB devices.


## Preview build artifacts and GitHub Releases

See [preview release procedure and feature limitations](docs/release-preview.md).

Every successful CI run uploads separate artifacts for the Windows desktop manager, Linux desktop manager, UEFI x64 GRUB validation image, and Legacy BIOS GRUB validation ISO. These are engineering preview outputs, not a finished multiboot USB installer.

### Create a draft preview release

Push a version tag such as `v0.1.0-preview.1` after reviewing the workflow result. The release workflow waits for the Windows/Linux package jobs and both QEMU boot-validation jobs to pass, then creates a **draft prerelease** and attaches all four artifact groups. The release remains a draft for review; it is not marked as a stable release.

### Important feature status

- Desktop manager: ISO discovery and read-only Windows ISO inspection; existing Ventoy data-volume copy compatibility remains a separate optional workflow.
- UEFI x64: standalone GRUB stage-one boot validation passed under QEMU + OVMF.
- Legacy BIOS: GRUB stage-two El Torito ISO validation passed under QEMU + SeaBIOS.
- Native BootPro Windows ISO boot through iPXE/wimboot: **not implemented**.
- Final raw USB image, GPT/MBR selection flow, two-confirmation USB installer/updater: **not implemented**.
- Secure Boot: **not supported in this preview**.
- Physical USB and motherboard testing: **not performed**.

Do not use these preview artifacts to install Windows. The boot-validation artifacts only verify that the respective GRUB menu starts; they do not start Windows Setup or create a final multiboot USB.
