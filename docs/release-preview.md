# BootPro preview release procedure

## What the preview contains

The CI pipeline produces these separately labeled assets:

- `BootPro-Windows-x64.zip`: PyInstaller desktop ISO manager for Windows.
- `BootPro-Linux-x64.tar.gz`: PyInstaller desktop ISO manager for Linux.
- `BootPro-UEFI-x64-Stage1`: standalone UEFI GRUB stage-one payload.
- `BootPro-Legacy-BIOS-Stage2`: GRUB BIOS validation payload.
- `BootPro-iPXE-UEFI-Build`: pinned iPXE EFI binary, build information, license report, local configuration, and source archive.
- `BootPro-wimboot-2.9.0`: checksum-verified wimboot binary and matching source archive.

These assets are **not** a finished multiboot USB product. The desktop manager can inspect Windows ISO files and stage selected Windows PE boot inputs onto an already-mounted FAT32 partition. The complete Windows boot handoff, Windows Setup source access, final USB writer, and data-preserving updater are still under development.

## Publish a draft release page

After CI for the exact commit is green, create and push a preview tag:

```sh
git fetch origin
git checkout feature/bootpro-cross-platform-installer
git pull --ff-only
git tag -a v0.1.0-preview.1 -m "BootPro 0.1.0 preview 1"
git push origin v0.1.0-preview.1
```

The tag-triggered workflow waits for application packaging, UEFI/GRUB compilation, BIOS/GRUB compilation, and the pinned iPXE/wimboot build and license-provenance job. If every required job succeeds, it creates a **draft prerelease** on GitHub and attaches the build artifacts. Review the generated notes and files before publishing. Do not mark this preview as a stable release.

## Validation boundary

- CI compiles UEFI and BIOS GRUB payloads and runs source-level tests.
- CI builds pinned iPXE, runs its per-binary license audit, and verifies the wimboot release checksum.
- QEMU firmware boot tests and disposable USB-image tests are intentionally excluded from CI; the project owner will perform manual USB/firmware validation.
- CI does not prove that Windows Setup boots.
- CI does not write to physical USB devices or internal disks.
- No physical motherboard/USB acceptance test is represented by CI results.

## Required work before a stable release

1. Complete the independent Windows ISO boot backend and verify the iPXE/wimboot handoff.
2. Prove ISO discovery, selected ISO handoff, WinPE media remount and Setup launch for supported Windows 10/11 media.
3. Build the final MBR USB layout with FAT32 boot partition and NTFS data partition; validate BIOS and UEFI removable-media boot from the same USB manually.
4. Implement a USB installer with device model/capacity display and two explicit confirmations, restricted to the selected USB only.
5. Implement in-place BootPro updates that preserve ISO files and user data.
6. Run physical-hardware tests and publish a support matrix. Secure Boot remains unsupported until separately validated.
