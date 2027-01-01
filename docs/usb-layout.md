# BootPro USB disk layout

## Intended layout

The final removable USB device uses an MBR partition table with two primary
partitions:

| Partition | Type | Purpose |
|---|---|---|
| 1 | FAT32, active, label BOOTPRO | GRUB2 BIOS files, EFI fallback application, iPXE EFI, wimboot, generated menus, staged WinPE files |
| 2 | NTFS, label BOOTDATA | Original Windows ISO files under ISO/ and other large data |

The FAT32 partition is deliberately small but large enough for the bootloader,
iPXE, wimboot, and Windows PE boot.wim files. NTFS stores the original ISO
because FAT32 cannot store files at or above 4 GiB.

## Firmware paths

- Legacy BIOS: GRUB2 i386-pc boot code in the MBR and core image in the
  post-MBR embedding area; GRUB reads its modules and configuration from
  partition 1.
- UEFI x64: EFI removable-media fallback path
  EFI/BOOT/BOOTX64.EFI on partition 1.
- Secure Boot is unsupported in v1.
- The active firmware mode is determined by the firmware boot entry. BootPro
  cannot switch a running UEFI boot into Legacy BIOS or vice versa.

## Disposable QEMU image validation

scripts/test-usb-image-qemu.sh creates a temporary 1 GiB image file, writes an
MBR partition table, formats only loop partitions belonging to that temporary
file, installs GRUB BIOS boot code, copies the UEFI fallback application, and
boots the image as USB storage in SeaBIOS and OVMF.

The script:
- Requires root because loop devices and filesystems are created.
- Creates the image under a temporary directory.
- Verifies that the backing device is a /dev/loop device.
- Detaches the loop device and removes the temporary directory on exit.
- Never accepts a physical disk or USB device as an argument.

A successful QEMU test validates the MBR/FAT32/NTFS layout and GRUB startup
path only. It does not validate real USB hardware, a Windows ISO, wimboot,
Windows Setup, or the final USB writer.

## Final USB writer safety requirements

The production writer must:
1. Enumerate only removable USB devices using OS-level bus/removable metadata.
2. Exclude the system/boot disk and any device with an OS/system volume.
3. Display the exact model, stable device identifier, capacity, and current
   partitions before asking for confirmation.
4. Require two separate confirmations; the second must require typing an
   exact erase phrase containing the selected device identifier.
5. Re-enumerate the selected device immediately before writing and compare its
   stable identity and capacity to the confirmed values.
6. Write only to that selected USB device. Never accept an arbitrary path or
   infer the target from a drive letter alone.
7. Verify the partition table, filesystem labels, boot files, and hashes after
   writing.
8. Keep the boot/staging environment read-only with respect to internal disks.

The QEMU image builder is not the production USB writer.
