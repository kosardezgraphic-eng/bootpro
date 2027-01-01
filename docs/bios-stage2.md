# BootPro Legacy BIOS — Stage 2

## Scope

This stage builds a GRUB2 Legacy BIOS validation image and boots it with QEMU's SeaBIOS firmware. It confirms that the BIOS-target GRUB configuration starts and can report the detected platform.

The output is an El Torito BIOS-bootable ISO at:

`build/bios/BootPro-BIOS-Stage2.iso`

**Important limitation:** this is a BIOS boot validation ISO, not yet the final raw USB image with an installed MBR and partition layout. The current test boots it as virtual CD media. USB MBR installation and removable-disk validation are a later, separately tested stage.

## Build locally (Debian/Ubuntu)

Install dependencies:

```sh
sudo apt-get update
sudo apt-get install -y grub-common grub-pc-bin xorriso qemu-system-x86
```

Build and test:

```sh
bash scripts/build-bios.sh
bash scripts/test-bios-qemu.sh
```

The QEMU test uses SeaBIOS and a temporary log. It does not attach host disks, loop devices, or physical USB drives and cannot modify them.

## Limitations

- BIOS x86 validation only; this does not add BIOS boot support to the UEFI image.
- The output is an ISO test image, not the final USB MBR image.
- No Windows ISO boot backend or Windows Setup launch is included.
- No disk partitioning, formatting, conversion, or boot-sector installation is performed.
- QEMU/SeaBIOS validation is not physical-hardware validation.
- Windows 11 installation in Legacy BIOS + MBR is not an officially supported configuration.

## Licensing

GRUB2 is GPL-licensed. Any redistributed boot artifact must include the applicable license notices and corresponding source or another compliant source offer for the exact GRUB build.
