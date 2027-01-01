# Windows ISO boot-payload staging

## User-approved data layout

The Windows ISO remains byte-for-byte unchanged on the large NTFS data
partition. BootPro extracts only the small set of Windows PE boot inputs to
the already-mounted FAT32 boot partition, under a content-addressed directory:

```text
FAT32:/
  BootPro/
    Images/
      <first-16-hex-digits-of-ISO-SHA256>/
        bootmgr
        BCD
        boot.sdi
        boot.wim

NTFS:/
  ISO/
    Windows-11.iso
```

The staging implementation uses PyCdlib to enumerate ISO-9660, Joliet, and
UDF namespaces (preferring UDF when present) and copies these files read-only. It also writes a per-ISO metadata file and refreshes the
BootPro-generated local iPXE and Legacy BIOS menu files:

- `/bootmgr` → `bootmgr`
- `/boot/BCD` → `BCD`
- `/boot/boot.sdi` → `boot.sdi`
- `/sources/boot.wim` → `boot.wim`

The four flat names are the input convention documented by iPXE wimboot.
The content-addressed directory prevents two different ISO images from
silently replacing each other's boot payload. Existing payload folders are
never overwritten. Each extracted file is hashed while copying, written via
a temporary file, and atomically renamed after the write completes. Generated
menu files are updated only when they contain BootPro's generated-file marker;
existing user-authored files are refused.

## Safety boundary

`stage_windows_boot_payload()` accepts an ISO path and an already-mounted
destination directory. It does not discover disks, mount volumes, format,
partition, write an MBR/GPT, alter a bootloader, or touch any other device.
The caller must identify the correct FAT32 boot partition. The original ISO
is opened read-only and is not modified.

This stage rejects missing required files, files exceeding FAT32's maximum
single-file size, insufficient free space, and an existing destination
folder. It does not yet prove compatibility with every UDF variant or prove that the
extracted payload boots.

## Boot chain status

The BIOS and UEFI menu generators and the build-time component staging are
present. The build scripts place the pinned iPXE EFI binary and verified
wimboot binary under `BootPro/Tools/`. The remaining gate is the complete
handoff using official Windows 10 and Windows 11 boot.wim images.
The UEFI iPXE build is pinned to source commit
`12798ec29aa8a64d8675c4378b99f5fe28447afb`; wimboot v2.9.0 is fetched only after
its SHA-256 is checked. Network boot is not used.

The direct GRUB UDF loopback → wimboot handoff is documented as unsupported
with the current upstream interfaces. GRUB's UDF module does not export its
loopback filesystem to a chainloaded EFI application. BootPro therefore keeps
the iPXE/wimboot handoff and FAT32 staging path until a different supported
handoff is proven. See `docs/architecture-decision-direct-iso.md`.

After WinPE starts, another implementation stage must locate the original ISO
on NTFS, expose its installation files to Windows Setup, and launch Setup.
PowerShell Storage cmdlets and ImDisk are compared in
`docs/winpe-source-access-options.md`; no method has been selected yet.
The ISO being present on NTFS does not by itself guarantee that WinPE can
access it. This requires an actual WinPE test with Windows 10 and Windows 11
installation media.

## References

- https://ipxe.org/wimboot
- https://ipxe.org/appnote/wimboot_architecture
- https://github.com/ipxe/wimboot/tree/master/test
