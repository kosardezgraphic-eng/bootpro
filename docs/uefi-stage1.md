# BootPro UEFI x64 — Stage 1

## Scope

This stage produces a standalone GRUB2 EFI application at:

`EFI/BOOT/BOOTX64.EFI`

It is intended for x86_64 UEFI removable media and embeds the BootPro stage-one menu. It does not contain a Windows ISO boot backend, an installer, a partition writer, or Legacy BIOS boot code.

## Build locally (Debian/Ubuntu)

Install the build and test dependencies:

```sh
sudo apt-get update
sudo apt-get install -y grub-common grub-efi-amd64-bin dosfstools mtools qemu-system-x86 ovmf
```

Build:

```sh
bash scripts/build-uefi.sh
```

The generated file is `build/uefi/EFI/BOOT/BOOTX64.EFI`. The output is a standalone GRUB EFI application; the GRUB configuration is embedded at build time.

## QEMU + OVMF test

```sh
bash scripts/test-uefi-qemu.sh
```

The test creates a temporary FAT image, copies the EFI application to the removable-media fallback path, starts QEMU with OVMF, and checks for the stage-one marker on the serial console. The temporary image is deleted on exit. This test does not write to host disks or USB devices.

## Current limitations

- Secure Boot is not supported in this first-stage build. Disable Secure Boot in firmware for a physical test.
- UEFI x64 only. No IA32 UEFI, ARM64, or Legacy BIOS support yet.
- The menu is a bootloader smoke test, not the final ISO-selection interface.
- QEMU/OVMF validation is not physical-hardware validation.
- Windows 10/11 setup has not been booted in this stage.
- No partitioning, formatting, disk conversion, BCD modification, or target-disk write operation is included.

## GRUB licensing

GRUB is GPL-licensed. This repository stores the build recipe and configuration, not a prebuilt GRUB binary. CI obtains GRUB from the Ubuntu distribution packages and records the package version in its job log. Any redistributed EFI artifact must be accompanied by the applicable GPL license text, corresponding GRUB source (or a compliant written offer), and notices for the exact package/build used. Do not treat the CI artifact as a complete commercial redistribution bundle until that compliance package is assembled.
