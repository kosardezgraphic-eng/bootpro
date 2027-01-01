# BootPro WinPE startup. Never partitions, formats, or writes to disks.
$ErrorActionPreference = 'Continue'
function Write-Status([string]$Message) { Write-Host ''; Write-Host $Message -ForegroundColor Cyan }
function Get-BootDataVolumes {
    try { @(Get-Volume -ErrorAction Stop | Where-Object { $_.FileSystemLabel -eq 'BOOTDATA' -and $_.FileSystem -eq 'NTFS' -and $_.DriveLetter }) }
    catch { @() }
}
function Get-InstallImages([string]$Root) {
    $folder = Join-Path $Root 'ISO'
    if (-not (Test-Path -LiteralPath $folder -PathType Container)) { return @() }
    @(Get-ChildItem -LiteralPath $folder -Filter '*.iso' -File -ErrorAction SilentlyContinue | Sort-Object Name)
}
while ($true) {
    Clear-Host
    Write-Host 'BootPro - Windows Setup' -ForegroundColor Green
    Write-Host '1. Start Windows installation'
    Write-Host '2. Restart'
    Write-Host '3. Shut down'
    $choice = Read-Host 'Select an option'
    if ($choice -eq '2') { wpeutil reboot; break }
    if ($choice -eq '3') { wpeutil shutdown; break }
    if ($choice -ne '1') { continue }
    $volumes = @(Get-BootDataVolumes)
    if ($volumes.Count -eq 0) { Write-Status 'BOOTDATA NTFS volume not found.'; Read-Host 'Press Enter'; continue }
    $candidates = @()
    foreach ($volume in $volumes) { $candidates += Get-InstallImages "$($volume.DriveLetter):\" }
    if ($candidates.Count -eq 0) { Write-Status 'No ISO files found in BOOTDATA:\ISO.'; Read-Host 'Press Enter'; continue }
    for ($i=0; $i -lt $candidates.Count; $i++) { Write-Host ("{0}. {1}" -f ($i+1),$candidates[$i].Name) }
    $raw = Read-Host 'Enter ISO number (or B to go back)'
    if ($raw -match '^[Bb]$') { continue }
    $number = 0
    if (-not [int]::TryParse($raw,[ref]$number) -or $number -lt 1 -or $number -gt $candidates.Count) { Write-Status 'Invalid selection.'; Read-Host 'Press Enter'; continue }
    $iso = $candidates[$number-1].FullName
    try {
        Write-Status "Mounting ISO read-only: $($candidates[$number-1].Name)"
        $diskImage = Mount-DiskImage -ImagePath $iso -Access ReadOnly -PassThru -ErrorAction Stop
        $mounted = $diskImage | Get-Volume | Where-Object DriveLetter | Select-Object -First 1
        if (-not $mounted) { throw 'No drive letter was assigned to the mounted ISO.' }
        $setup = "$($mounted.DriveLetter):\setup.exe"
        if (-not (Test-Path -LiteralPath $setup -PathType Leaf)) { throw 'setup.exe not found in ISO root.' }
        Write-Status 'Starting Microsoft Windows Setup. BootPro will not modify disk partitions.'
        Start-Process -FilePath $setup -Wait
        Dismount-DiskImage -ImagePath $iso -ErrorAction SilentlyContinue
    } catch {
        Write-Status ("Could not start ISO: " + $_.Exception.Message)
        if ($iso) { Dismount-DiskImage -ImagePath $iso -ErrorAction SilentlyContinue }
    }
    Read-Host 'Press Enter to return to BootPro'
}
