# Native Windows ISO boot backend

## Architecture decision: independent of Ventoy

BootPro does not install, invoke, embed, or redistribute Ventoy. The USB design
uses a small FAT32 boot partition and a larger NTFS data partition:

- FAT32: GRUB2, the UEFI iPXE loader, wimboot, generated BootPro menus, and the
  small Windows PE boot payload for each staged ISO.
- NTFS: the original Windows ISO files, stored unchanged under `/ISO`.

The ISO is opened read-only. BootPro stages only these four files onto FAT32:

- `/bootmgr` → `BootPro/Images/<digest>/bootmgr`
- `/boot/BCD` → `BootPro/Images/<digest>/BCD`
- `/boot/boot.sdi` → `BootPro/Images/<digest>/boot.sdi`
- `/sources/boot.wim` → `BootPro/Images/<digest>/boot.wim`

The digest folder prevents collisions between different ISO versions. The
staging code refuses to overwrite an existing payload folder and verifies
file data while copying. It never partitions, formats, mounts, or writes to
any disk other than the already-mounted destination directory explicitly
selected by the application.

## Firmware-specific boot handoff

The active firmware mode is determined by how the motherboard starts the USB.
GRUB cannot convert a UEFI boot into Legacy BIOS or the reverse.

### Legacy BIOS

The intended path is GRUB2's BIOS-only `linux16` + `initrd16` interface:
GRUB reads the staged FAT32 files and passes them to wimboot as named CPIO
entries (`bootmgr`, `BCD`, `boot.sdi`, and `boot.wim`). This avoids asking
iPXE BIOS to read a local filesystem; upstream iPXE does not provide general
local-disk filesystem access in BIOS mode.

This exact Windows handoff is not yet integrated into the production GRUB
configuration and is not yet validated against a real Windows boot.wim.

### UEFI x64

The intended path is GRUB2 → local iPXE EFI → generated
`BootPro/bootpro.ipxe` menu → wimboot. The iPXE build is pinned to source
commit `12798ec29aa8a64d8675c4378b99f5fe28447afb` (iPXE v2.0.0). Its EFI
configuration includes the upstream `DOWNLOAD_PROTO_FILE` local filesystem
protocol. The bootstrap script chains to the local FAT32 menu, and the menu
uses `file:/` URIs to load the staged payload and wimboot. It emits no
network boot commands.

The OVMF test `scripts/test-uefi-ipxe-qemu.sh` exercises the complete local
handoff: GRUB finds and starts the iPXE EFI binary, iPXE chains the local menu,
and iPXE reads a test file from the FAT32 EFI filesystem. This proves only the
GRUB-to-iPXE local-file handoff; it does not prove that a Windows image boots.

## wimboot version and behavior

BootPro pins the official iPXE wimboot v2.9.0 release. The binary SHA-256 is:

`5f067ccdc4d084d5bf77b6c853bd0f8402dfc2b4cd1b103d358993ae97fae8e3`

The fetch script refuses a binary whose hash differs and also downloads the
matching source archive. wimboot's documented virtual filesystem exposes the
named BCD, SDI, and WIM files at the paths expected by Windows Boot Manager.
On UEFI it can extract `bootmgfw.efi` from the supplied WIM and automatically
patch the BCD's executable paths. Version 2.9.0 also added extraction of
`boot.stl`, required for Windows 11 24H2 and newer boot images.

References:
- https://ipxe.org/wimboot
- https://ipxe.org/appnote/wimboot_architecture
- https://github.com/ipxe/wimboot/releases/tag/v2.9.0
- https://github.com/ipxe/ipxe/blob/v2.0.0/src/config/general.h

## Windows Setup source files after WinPE starts

Booting `boot.wim` only starts WinPE. It does not by itself make the original
ISO's installation files visible to WinPE. Windows Setup still needs the
complete installation source, including `setup.exe` and the required
`sources` files.

The next stage must implement and test one local-only method to expose the
unchanged ISO's contents to WinPE. The preferred native candidate is to create
a BootPro-specific copy of boot.wim and add the matching WinPE optional
components required for PowerShell and StorageWMI. The WinPE startup script
could then use the Storage module's Mount-DiskImage cmdlet to mount the
unchanged ISO from NTFS and launch setup.exe from the mounted volume.

This candidate has important prerequisites:
- The matching Windows ADK and WinPE add-on must supply the correct optional
  component CABs and language packages.
- Windows 11 Setup's WinPE image must include WinPE-WMI and
  WinPE-SecureStartup as required by Microsoft's deployment guidance.
- BootPro must modify only its staged boot.wim copy on FAT32, never the source
  ISO, and must verify the image can be mounted and serviced successfully.
- The exact Mount-DiskImage + Setup flow must be tested on real Windows 10 and
  Windows 11 media before it is treated as supported.

The alternative is to create a verified expanded installation-source
directory on NTFS while retaining the original ISO unchanged. This costs
additional USB space but avoids adding PowerShell and StorageWMI to WinPE.
A third option is a separately packaged and license-compliant ISO virtual-drive
driver with a documented signature and compatibility story.

No method is to be claimed as working until Windows 10 and Windows 11 Setup
actually launch from WinPE and can read the complete source files.

## Experimental WinPE customization scripts

Two scripts now implement a testable prototype for the source-access stage:

- `scripts/patch-winpe.ps1` copies the supplied `boot.wim` to a separate output file, services only that copy with matching WinPE optional-component CABs and language packages, then injects the BootPro startup script. It refuses to overwrite an existing output or modify the source WIM.
- `scripts/winpe-startup.ps1` searches only NTFS volumes labelled `BOOTDATA`, lists `ISO/*.iso`, mounts the selected image with `-Access ReadOnly`, checks for root-level `setup.exe`, launches it, and returns to a small restart/shutdown menu after Setup exits.

Example from an elevated Windows ADK PowerShell environment (use the matching ADK WinPE OC folder and language):

```powershell
.\scripts\patch-winpe.ps1 -SourceBootWim .\sources\boot.wim -OutputBootWim .\build\bootpro.wim -WinPEOcRoot 'C:\Program Files (x86)\Windows Kits\10\Assessment and Deployment Kit\Windows Preinstallation Environment\amd64\WinPE_OCs' -Language en-us -ImageIndex 2
```

The default image index is 2 because Windows installation media commonly stores Windows Setup in index 2; this must be verified with `dism /Get-WimInfo` for each source ISO. The correct language package folder must exist. The script intentionally fails if required CABs are missing.

This is an experimental prototype, not a validated installer backend. In particular, WinPE optional-component availability and cmdlet support can vary with ADK/WinPE build. The scripts have source-level safety tests, but still require execution against matching Windows 10 and Windows 11 ISO/ADK combinations. Do not replace the staged `boot.wim` or publish support claims until those end-to-end tests pass. The WinPE script itself does not invoke DiskPart or issue partition, format, conversion, or bootloader-write commands.

## GPT, MBR, and safety rules

- UEFI boot is the supported Windows 11 installation path and requires a GPT
  target disk for the normal supported installation.
- Legacy BIOS boot is available only where the hardware supports it. Windows
  11 in Legacy BIOS + MBR is not an officially supported configuration.
- BootPro reports the active firmware mode. To switch modes, the user must
  restart and choose the other USB boot entry in firmware setup/boot menu.
- BootPro must not run DiskPart `clean`, `format`, `convert`, `bcdboot`,
  or equivalent target-disk modification commands.
- The Windows Setup environment itself has its own disk tools. BootPro cannot
  prevent a user from manually changing disks inside Windows Setup; the
  BootPro boot/staging code must not initiate such operations.
- Secure Boot is not supported in v1. No TPM, Secure Boot, or Windows 11
  hardware requirement bypasses are permitted.

## Current implementation status

Implemented:
- Read-only ISO-9660 Windows media inspection.
- Read-only discovery of mounted removable USB partitions.
- UI selection limited to mounted FAT32 partitions on USB devices.
- Safe extraction of the four wimboot inputs to a unique folder on FAT32.
- Local-only iPXE menu generator with filename/metadata sanitization.
- Pinned iPXE and wimboot build/fetch scripts; GRUB builds include UDF and
  loopback readers; the build scripts assemble iPXE and wimboot into the
  intended UEFI/BIOS USB directory layout.

Not complete:
- UEFI/BIOS QEMU tests with official Windows 10 and Windows 11 ISO images.
- Production validation of firmware-specific wimboot handoff.
- QEMU boot using a real Windows 10/11 `boot.wim`.
- WinPE access to the complete installation source on NTFS.
- Automatic Windows Setup launch and clean return/reboot behavior.
- Final MBR USB partition table, FAT32/NTFS formatter, USB-only two-confirmation
  installer, non-destructive updater, and physical hardware testing.

Until all missing items pass, BootPro must be described as a development
preview, not a finished multiboot installer.
