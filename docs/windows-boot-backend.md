# Windows ISO boot backend: engineering decision

## Decision

Do not use GRUB `loopback` as a Windows installer boot implementation. The current GRUB menu is a discovery/preview menu only; it does not boot Windows Setup.

The production backend must provide ISO-as-virtual-optical-media semantics (the approach documented by Ventoy) or an independently implemented equivalent. A WIMBOOT path may be offered only as a separately tested fallback for supported official Windows ISO images.

## Firmware and target-disk rules

- Firmware chooses whether the USB starts in UEFI or Legacy BIOS mode. BootPro cannot switch that mode from GRUB.
- UEFI is the supported Windows 11 installation path and expects a GPT target disk.
- Legacy/CSM is not an officially supported Windows 11 installation path.
- A menu item may report the active firmware mode and guide the user back to firmware setup; it must never claim that selecting GPT/MBR changes firmware mode.
- BootPro must not inspect or alter the target disk's partition table as part of this flow.

## Existing Ventoy compatibility path

For users who already have a Ventoy USB, BootPro can manage its mounted data partition without installing or updating the Ventoy bootloader. The manager copies ISO files only after confirmation, uses exclusive/non-overwriting destination creation, writes to a temporary non-ISO filename, reads the copy back to verify SHA-256, and then renames it to the final ISO filename. A collision produces a numbered filename; existing files are not replaced. This interoperates with the user's already-installed Ventoy runtime and does not redistribute Ventoy code or binaries.

In this mode, Ventoy—not BootPro—provides the actual ISO boot. Ventoy's normal mode emulates the ISO as virtual optical media; its WIMBOOT mode is a fallback for official Windows ISO files if normal mode has a firmware compatibility issue. The motherboard firmware still selects UEFI or Legacy boot mode. BootPro cannot switch that mode from GRUB.

## Current safe preflight implementation

BootPro now includes a read-only ISO-9660 inspector. It checks for the Windows setup file layout (`BOOTMGR`, `BOOT/BCD`, `SOURCES/BOOT.WIM`, and `EFI/BOOT/BOOTX64.EFI`), validates the El Torito boot catalog entries, and can report a SHA-256 digest. The desktop manager exposes this through **Inspect selected ISO**. This confirms media structure only; it does not prove that a given firmware can boot the image and does not launch Windows Setup.

Windows-named ISO entries in the GRUB preview menu explicitly report that the Windows boot backend is not installed. They are no longer shown with a misleading generic loopback action.

## Non-destructive requirements

The Windows backend must:
1. Keep the original ISO byte-for-byte unchanged.
2. Never run DiskPart, format, clean, partition, convert, or equivalent disk-writing commands.
3. Never automatically convert a target disk from MBR to GPT or GPT to MBR.
4. Keep all ISO files and user data on the USB unchanged.
5. On setup failure, provide a documented restart path to the BootPro menu. If the alternate firmware mode is needed, explain that the user must select the corresponding USB entry in firmware boot selection.
6. Treat Secure Boot as a separate compatibility requirement; do not silently disable it or bypass signature validation.

## Dependency and licensing gate

Ventoy is GPL-3.0. Its source or binaries must not be copied, linked, or redistributed in BootPro until the project license and distribution model have been explicitly reconciled with GPL-3.0 obligations. Ventoy's documented WIMBOOT image also contains Windows boot files extracted from Windows installation media; BootPro must not redistribute those Microsoft files as a bundled proprietary asset.

BootPro's existing-Ventoy compatibility mode does not bundle or invoke Ventoy's installer; it only writes ISO data files to a mounted volume the user selected. A future native boot backend must use one of these approaches:
- a separately packaged, license-compatible backend with complete notices and source obligations; or
- a user-supplied backend artifact whose provenance, integrity, and license are checked before use.

No third-party binary is to be downloaded and executed implicitly by the installer.

## Acceptance tests before calling this feature complete

- Test Windows 10 and Windows 11 official ISO images on UEFI and, where supported, Legacy BIOS.
- Verify ISO hashes before and after boot.
- Verify both firmware paths on physical hardware, not only a VM.
- Test Secure Boot enabled and disabled, documenting exact supported behavior.
- Confirm setup failure/restart returns to BootPro without modifying the USB or target disk.
- Confirm the backend does not expose disk-write operations.
- Keep automated tests and physical-hardware test results separate in release notes.

Until these conditions pass, Windows ISO boot must remain explicitly marked as not implemented.
