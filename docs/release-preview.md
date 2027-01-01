# BootPro preview release procedure

## What the preview contains

The CI pipeline produces four separately labeled assets:

- `BootPro-Windows-x64.zip`: PyInstaller desktop ISO manager for Windows.
- `BootPro-Linux-x64.tar.gz`: PyInstaller desktop ISO manager for Linux.
- `BootPro-UEFI-x64-Stage1`: standalone UEFI GRUB validation payload.
- `BootPro-Legacy-BIOS-Stage2`: GRUB BIOS El Torito validation ISO and marker.

These assets are **not** a finished multiboot USB product. The desktop manager can inspect ISO files and has a compatibility workflow for copying ISOs onto an already-installed Ventoy data volume. The native BootPro Windows ISO boot engine, final USB layout/installer, and update-preserving USB updater are not implemented.

## Publish a draft release page

After CI for the exact commit is green, create and push a preview tag:

```sh
git fetch origin
git checkout feature/bootpro-cross-platform-installer
git pull --ff-only
git tag -a v0.1.0-preview.1 -m "BootPro 0.1.0 preview 1"
git push origin v0.1.0-preview.1
```

The tag-triggered workflow waits for all application packaging, UEFI/OVMF, and BIOS/SeaBIOS jobs. If every required job succeeds, it creates a **draft prerelease** on GitHub and attaches the four asset groups. Review the generated notes and files before publishing. Do not mark this preview as a stable release.

## Validation boundary

- QEMU + OVMF proves the UEFI GRUB test menu starts in that virtual firmware.
- QEMU + SeaBIOS proves the BIOS GRUB validation ISO starts in that virtual firmware.
- Neither test boots Windows Setup.
- Neither test writes to a physical USB or internal disk.
- No physical motherboard/USB acceptance test is represented by these CI results.

## Required work before a stable release

1. Implement and license-audit the independent Windows ISO boot backend (iPXE/wimboot path).
2. Prove ISO discovery, selected ISO handoff, WinPE media remount and Setup launch for supported Windows 10/11 media.
3. Build the final MBR USB layout with FAT32 boot partition and NTFS data partition; validate BIOS and UEFI removable-media boot from the same USB.
4. Implement USB installer with device model/capacity display and two explicit confirmations, restricted to the selected USB only.
5. Implement in-place BootPro updates that preserve ISO files and user data.
6. Run physical-hardware tests and publish a support matrix. Secure Boot remains unsupported until separately validated.
