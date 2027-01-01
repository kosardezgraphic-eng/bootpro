# WinPE ISO source-access options: PowerShell vs. ImDisk

## Scope

After wimboot starts WinPE, the original Windows ISO remains on the USB NTFS
data partition. WinPE must expose the ISO contents as a readable volume before
it can launch the original `setup.exe`. This stage must not modify either the
ISO or any target disk.

## Option A — native PowerShell Storage cmdlets

Implementation:
- Add matching WinPE optional components from the exact same ADK build and
  architecture as the source `boot.wim`.
- Required candidates include WinPE-WMI, WinPE-NetFX, WinPE-Scripting,
  WinPE-PowerShell, WinPE-StorageWMI and their matching language CABs.
- Use `Get-DiskImage` / `Mount-DiskImage -Access ReadOnly` to mount the ISO,
  resolve the mounted volume, verify `setup.exe`, then launch it.
- Dismount the ISO after Setup exits.

Advantages:
- Uses Microsoft's own WinPE optional components and Storage cmdlets.
- No third-party kernel-mode driver is added.
- No extra driver INF/CAT installation or third-party driver signing chain.
- UDF and ISO file-system handling are supplied by Windows.
- PowerShell is already needed for the planned BootPro WinPE launcher.

Costs and risks:
- More WinPE CABs and language packages increase boot.wim size and servicing
  work.
- All optional components must exactly match the source WinPE build and
  architecture; mixing ADK versions is unsupported.
- The availability and behavior of `Mount-DiskImage` inside the exact
  installation-media WinPE image still requires a real WinPE test. Microsoft's
  PowerShell/WinPE documentation describes adding the PowerShell OCs, but it
  does not by itself prove this particular ISO-mount workflow.

## Option B — ImDisk virtual CD driver

Implementation:
- Include the ImDisk x64 driver package, INF, catalog, service/helper and
  command-line utility in the customized WinPE image.
- Load/install the driver in WinPE, create a read-only virtual CD device backed
  by the ISO file on BOOTDATA, verify the mounted volume and `setup.exe`,
  then launch Setup.
- Remove the virtual device after Setup exits.

Advantages:
- Provides an explicit virtual disk/CD device abstraction.
- Can avoid the larger PowerShell optional-component dependency set if the
  chosen driver package works with the source WinPE.

Costs and risks:
- Requires a kernel-mode driver, not merely a PowerShell script.
- The exact SYS/INF/CAT package and its Authenticode signature chain must be
  checked on the actual Windows 10 and Windows 11 WinPE builds. Turning Secure
  Boot off does not mean that x64 kernel-mode driver signature enforcement is
  disabled.
- Adds driver loading, service, device lifecycle, error handling and
  uninstall/cleanup code to WinPE.
- The current upstream ImDisk project describes its design as legacy and not
  recommended for recent Windows versions; it is maintained but no longer
  actively developed for new features.
- The repository's license file describes MIT-licensed core code plus
  GPL-licensed and BSD-derived portions. Distribution would require exact
  component/source/license review; a commercial alternative license may be
  available from the maintainer.

## Comparison

| Criterion | PowerShell Storage cmdlets | ImDisk |
|---|---|---|
| Code volume | Lower; mount, verify, launch, dismount | Higher; driver install/load, create device, mount, cleanup |
| WinPE additions | Several matching Microsoft OCs and language CABs | Driver, INF/CAT, helper/service and CLI |
| Kernel driver | No additional third-party driver | Yes |
| Driver signature work | No extra third-party driver signature | Mandatory verification of exact x64 package |
| License | Microsoft ADK/WinPE component terms | Mixed MIT/GPL/BSD components; exact package review |
| Modern Windows risk | Mainly WinPE OC compatibility | Legacy driver design and WinPE compatibility |
| Current BootPro prototype | PowerShell path exists but is unvalidated | Not implemented |

## Decision status

**Prototype choice: PowerShell Storage cmdlets.** The first implementation
uses Microsoft's WinPE PowerShell and StorageWMI optional components, then
mounts the original ISO with Mount-DiskImage -Access ReadOnly. This is a
prototype choice, not a claim that the cmdlet is already proven inside every
Windows 10/11 WinPE build.

The scripts are:
- scripts/patch-winpe.ps1 — creates a separate customized boot.wim copy and
  adds matching optional components.
- scripts/winpe-startup.ps1 — finds BOOTDATA, lists ISO files, mounts the
  selected ISO read-only, validates the installation source and launches
  setup.exe.

ImDisk is deferred. Do not add its driver until its exact package, signature,
compatibility and license artifacts have been reviewed. Neither path may
write to or repartition any disk.
