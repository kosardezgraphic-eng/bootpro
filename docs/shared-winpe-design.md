# Shared WinPE design and validation status

## Goal

BootPro uses one customized x64 Windows PE image for both firmware paths.
The motherboard firmware still determines the boot path; BootPro does not
switch a running machine between UEFI and Legacy BIOS.

- UEFI: UEFI boot manager -> wimboot -> shared BootPro boot.wim.
- Legacy BIOS: BIOS boot manager -> wimboot -> the same shared BootPro boot.wim.
- WinPE discovers the NTFS volume labelled BOOTDATA, lists ISO files in \ISO,
  mounts the selected ISO read-only, validates the Windows Setup source, and
  launches setup.exe.

The boot managers and firmware handoff remain firmware-specific. The WinPE
image and ISO-selection workflow are common.

## Implemented prototype

- scripts/patch-winpe.ps1 copies the source boot.wim to a separate output,
  adds matching WinPE WMI, NetFX, Scripting, PowerShell, and StorageWMI
  optional components, and injects the BootPro startup script.
- The patcher refuses to overwrite an existing output or modify the source
  WIM. It mounts and services only its private output copy.
- The patcher preserves the existing startnet.cmd encoding, avoids adding a
  second wpeinit command, and prevents duplicate BootPro startup injection.
- scripts/winpe-startup.ps1 imports the Storage module, finds only NTFS
  volumes labelled BOOTDATA, lists ISO files, mounts the chosen ISO with
  -Access ReadOnly, checks for setup.exe and an install.wim/esd/swm source,
  launches Windows Setup, and dismounts the ISO afterward.
- The desktop staging workflow now requires the prepared customized WIM,
  replaces the extracted stock boot.wim on FAT32 with that WIM, and copies
  the selected ISO to BOOTDATA:\ISO. It checks hashes and refuses to replace
  a different same-name ISO. FAT32 and BOOTDATA must be separate partitions
  on the same removable USB disk.
- The desktop workflow does not create the BOOTDATA partition. It must already
  exist, be mounted, use NTFS, and have the exact volume label BOOTDATA.
- Neither script nor the staging workflow contains commands to partition,
  format, convert, or erase disks.

## Build the shared WinPE image

Run in an elevated PowerShell session on Windows with the matching Windows
ADK and WinPE add-on installed. Use the ADK optional-component CABs and
language resources that match the source boot.wim build and architecture.

First inspect the source image:

    dism /Get-WimInfo /WimFile:D:\WinISO\sources\boot.wim

Then create a new output file (do not point OutputBootWim at the source):

    .\scripts\patch-winpe.ps1 -SourceBootWim 'D:\WinISO\sources\boot.wim' -OutputBootWim 'D:\BootProBuild\boot.wim' -WinPEOcRoot 'C:\Program Files (x86)\Windows Kits\10\Assessment and Deployment Kit\Windows Preinstallation Environment\amd64\WinPE_OCs' -Language 'en-us' -ImageIndex 2

The example index is not universal. Select the Windows Setup index reported
by DISM for the exact ISO. CABs and language packs must match the source WinPE
build. The script intentionally fails if required files are missing.

## Critical validation still required

The repository currently has no Windows ADK runner or official Windows 10/11
ISO in CI. Therefore source-level tests do not prove that the optional
components install successfully or that Mount-DiskImage works in the exact
WinPE build.

Before enabling this as the default production boot payload, validate all of
the following:

1. Build the shared WIM from a Windows 10 ISO using matching ADK packages.
2. Build the shared WIM from a Windows 11 ISO using matching ADK packages.
3. Boot the same customized WIM through OVMF UEFI and SeaBIOS Legacy paths.
4. Confirm the startup script discovers BOOTDATA and mounts the ISO read-only.
5. Confirm Windows Setup can read the complete install source and reaches the
   disk-selection page.
6. Confirm BootPro itself has not changed any internal disk.
7. Repeat with UEFI and Legacy BIOS boot from the same USB contents.

Until these tests pass, this is an implemented prototype, not a verified
Windows installer. Secure Boot remains unsupported in v1. Windows 11's
official hardware requirements are not bypassed. BootPro does not convert
GPT/MBR or perform destructive disk operations.
