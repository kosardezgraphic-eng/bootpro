# Stage 4 and Stage 5 implementation status

## Stage 4 — firmware-aware install menus

Implemented:
- UEFI iPXE menu labels the selected path as **GPT / UEFI**.
- The UEFI menu offers a restart instruction for users who need to select the
  Legacy BIOS / MBR firmware entry. It does not claim that iPXE can change
  firmware mode.
- Legacy BIOS GRUB menu labels Windows entries as **MBR / Legacy BIOS**.
- The BIOS menu offers a restart instruction for selecting the UEFI / GPT USB
  entry.
- Windows 11 Legacy BIOS entries display the unsupported-configuration
  warning.

Not implemented:
- Persisting the last choice made inside the boot menu. The current UEFI menu
  is iPXE. iPXE's normal local-file protocol is a download path; it does not
  provide general filesystem write support for saving a selection file to the
  USB. A persistent selection requires moving the selection state into a
  writable GRUB environment block or a separately designed trusted UEFI/WinPE
  state writer. BootPro must not claim that the current menu remembers the
  last boot-time selection.
- Automatically changing UEFI/Legacy firmware mode. This is impossible from
  an already-running bootloader; the user must restart and select the other
  firmware entry.

## Stage 5 — USB installer and updater

Implemented:
- `src/bootpro/core/usb_updater.py` updates only three allow-listed files:
  `EFI/BOOT/BOOTX64.EFI`, `BootPro/Tools/ipxe.efi`, and
  `BootPro/Tools/wimboot`.
- The updater requires a mounted FAT32 partition identified by the read-only
  removable-USB inventory and re-enumerates the same device/partition
  immediately before writing.
- Each file is copied to a temporary file, hash-verified, and atomically
  replaced. Files outside the allow-list are not deleted or changed.
- The GUI asks for the extracted `BootPro-UEFI-USB-Boot-Files` artifact and
  displays USB model, device path, and partition capacity before confirmation.
- The updater does not touch the NTFS `ISO` directory and does not update the
  BIOS MBR.

Not implemented:
- Initial USB creation/formatting and MBR partitioning.
- The two-confirmation erase flow for the initial installer.
- The complete Windows-side writer implementation.
- BIOS MBR/core.img installation and non-destructive BIOS bootloader update.
- Physical USB validation.

The initial writer remains disabled/unimplemented until it can enforce all of
the following: OS-verified USB bus/removable identity, exclusion of boot/system
disks, exact model and full-device capacity display, two independent
confirmations including an exact device-bound phrase, immediate device
re-enumeration, and writes exclusively to that same USB device. It must create
the FAT32 + NTFS MBR layout without ever selecting an internal disk by
fallback or guess.

No stage in this repository is allowed to partition, format, convert, or erase
an internal disk. Windows Setup's own disk tools are outside BootPro's control.
