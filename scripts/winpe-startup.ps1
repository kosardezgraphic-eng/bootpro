# BootPro WinPE startup. Shared by UEFI and Legacy BIOS boot paths.
# Reads BOOTDATA and mounts the selected ISO read-only; never alters partitions.
$ErrorActionPreference='Stop'
Set-StrictMode -Version Latest
function Write-Status([string]$Message) { Write-Host ''; Write-Host $Message -ForegroundColor Cyan }
function Get-BootDataVolumes {
 Import-Module Storage -ErrorAction Stop
 @(Get-Volume -ErrorAction Stop | Where-Object { $_.FileSystemLabel -eq 'BOOTDATA' -and $_.FileSystem -eq 'NTFS' -and $_.DriveLetter })
}
function Get-InstallImages([string]$Root) {
 $folder=Join-Path $Root 'ISO'
 if (-not (Test-Path -LiteralPath $folder -PathType Container)) { return @() }
 @(Get-ChildItem -LiteralPath $folder -Filter '*.iso' -File -ErrorAction SilentlyContinue | Sort-Object Name)
}
while ($true) {
 Clear-Host
 Write-Host 'BootPro - Windows Setup' -ForegroundColor Green
 Write-Host '1. Start Windows installation'
 Write-Host '2. Restart'
 Write-Host '3. Shut down'
 $choice=Read-Host 'Select an option'
 if ($choice -eq '2') { wpeutil reboot; break }
 if ($choice -eq '3') { wpeutil shutdown; break }
 if ($choice -ne '1') { continue }
 try { $volumes=@(Get-BootDataVolumes) }
 catch {
  Write-Status ("Storage support is unavailable in this WinPE image: "+$_.Exception.Message)
  Read-Host 'Press Enter to return'
  continue
 }
 if ($volumes.Count -eq 0) {
  Write-Status 'BOOTDATA NTFS volume not found.'
  Read-Host 'Press Enter to return'
  continue
 }
 $candidates=@()
 foreach ($volume in $volumes) { $candidates+=Get-InstallImages "$($volume.DriveLetter):\" }
 if ($candidates.Count -eq 0) {
  Write-Status 'No ISO files found in BOOTDATA:\ISO.'
  Read-Host 'Press Enter to return'
  continue
 }
 for ($i=0;$i -lt $candidates.Count;$i++) { Write-Host ("{0}. {1}" -f ($i+1),$candidates[$i].Name) }
 $raw=Read-Host 'Enter ISO number (or B to go back)'
 if ($raw -match '^[Bb]$') { continue }
 $number=0
 if (-not [int]::TryParse($raw,[ref]$number) -or $number -lt 1 -or $number -gt $candidates.Count) {
  Write-Status 'Invalid selection.'
  Read-Host 'Press Enter to return'
  continue
 }
 $iso=$candidates[$number-1].FullName
 $mountedImage=$false
 try {
  Write-Status "Mounting ISO read-only: $($candidates[$number-1].Name)"
  $diskImage=Mount-DiskImage -ImagePath $iso -Access ReadOnly -PassThru -ErrorAction Stop
  $mountedImage=$true
  $mountedVolumes=@($diskImage | Get-Disk | Get-Partition | Get-Volume | Where-Object DriveLetter)
  if ($mountedVolumes.Count -eq 0) { throw 'The mounted ISO did not expose a volume with a drive letter.' }
  $root="$($mountedVolumes[0].DriveLetter):\"
  $setup=Join-Path $root 'setup.exe'
  $sources=Join-Path $root 'sources'
  $installFiles=@('install.wim','install.esd','install.swm') | Where-Object { Test-Path -LiteralPath (Join-Path $sources $_) -PathType Leaf }
  if (-not (Test-Path -LiteralPath $setup -PathType Leaf)) { throw 'setup.exe was not found in the ISO root.' }
  if (@($installFiles).Count -eq 0) { throw 'No sources\install.wim, install.esd, or install.swm was found.' }
  Write-Status 'Starting Microsoft Windows Setup. BootPro will not modify disk partitions.'
  $process=Start-Process -FilePath $setup -Wait -PassThru -ErrorAction Stop
  Write-Status "Windows Setup exited with code $($process.ExitCode)."
 } catch { Write-Status ("Could not start Windows Setup: "+$_.Exception.Message) }
 finally { if ($mountedImage) { Dismount-DiskImage -ImagePath $iso -ErrorAction SilentlyContinue } }
 Read-Host 'Press Enter to return to BootPro'
}
