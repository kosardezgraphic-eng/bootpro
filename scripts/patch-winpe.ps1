[CmdletBinding()]
param(
 [Parameter(Mandatory=$true)][string]$SourceBootWim,
 [Parameter(Mandatory=$true)][string]$OutputBootWim,
 [Parameter(Mandatory=$true)][string]$WinPEOcRoot,
 [string]$Language='en-us',
 [ValidateRange(1,20)][int]$ImageIndex=2,
 [string]$StartupScript=(Join-Path $PSScriptRoot 'winpe-startup.ps1')
)
$ErrorActionPreference='Stop'
Set-StrictMode -Version Latest
function Invoke-Dism([string[]]$Arguments) {
 & dism.exe @Arguments
 if ($LASTEXITCODE -ne 0) { throw "DISM failed with exit code $LASTEXITCODE" }
}
$source=(Resolve-Path -LiteralPath $SourceBootWim).Path
$ocRoot=(Resolve-Path -LiteralPath $WinPEOcRoot).Path
$startup=(Resolve-Path -LiteralPath $StartupScript).Path
$output=[IO.Path]::GetFullPath($OutputBootWim)
$outputParent=Split-Path -Parent $output
if (-not (Test-Path -LiteralPath $outputParent -PathType Container)) { New-Item -ItemType Directory -Path $outputParent -Force | Out-Null }
if ($source -eq $output) { throw 'OutputBootWim must be separate; source boot.wim is never modified.' }
if (Test-Path -LiteralPath $output) { throw "Output exists; refusing to overwrite: $output" }
$required=@('WinPE-WMI','WinPE-NetFX','WinPE-Scripting','WinPE-PowerShell','WinPE-StorageWMI')
foreach ($name in $required) {
 $neutral=Join-Path $ocRoot "$name.cab"
 $localized=Join-Path (Join-Path $ocRoot $Language) "$($name)_$Language.cab"
 if (-not (Test-Path -LiteralPath $neutral -PathType Leaf)) { throw "Missing matching ADK package: $neutral" }
 if (-not (Test-Path -LiteralPath $localized -PathType Leaf)) { throw "Missing language package: $localized" }
}
$work=Join-Path ([IO.Path]::GetTempPath()) ("BootPro-WinPE-"+[guid]::NewGuid().ToString('N'))
$mount=Join-Path $work 'mount'
$mounted=$false
$completed=$false
New-Item -ItemType Directory -Path $work,$mount | Out-Null
try {
 Copy-Item -LiteralPath $source -Destination $output
 Invoke-Dism @('/Mount-Image',"/ImageFile:$output","/Index:$ImageIndex","/MountDir:$mount')
 $mounted=$true
 foreach ($name in $required) {
  $neutral=Join-Path $ocRoot "$name.cab"
  $localized=Join-Path (Join-Path $ocRoot $Language) "$($name)_$Language.cab"
  Invoke-Dism @("/Image:$mount",'/Add-Package',"/PackagePath:$neutral")
  Invoke-Dism @("/Image:$mount",'/Add-Package',"/PackagePath:$localized")
 }
 $bootProDir=Join-Path $mount 'Windows\System32\BootPro'
 New-Item -ItemType Directory -Path $bootProDir -Force | Out-Null
 Copy-Item -LiteralPath $startup -Destination (Join-Path $bootProDir 'winpe-startup.ps1')
 $startnet=Join-Path $mount 'Windows\System32\startnet.cmd'
 if (-not (Test-Path -LiteralPath $startnet)) { throw 'Selected WinPE image has no startnet.cmd.' }
 # Read text for idempotency checks, but append bytes using the file's detected
 # encoding so an existing UTF-16 startnet.cmd is not corrupted by ASCII append.
 $content=[IO.File]::ReadAllText($startnet)
 if ($content -match 'BOOTPRO_STARTUP_V1') { throw 'BootPro startup marker already exists.' }

 $encoding=[Text.Encoding]::ASCII
 $prefix=[IO.File]::ReadAllBytes($startnet)
 if ($prefix.Length -ge 2 -and $prefix[0] -eq 0xFF -and $prefix[1] -eq 0xFE) {
  $encoding=[Text.Encoding]::Unicode
 } elseif ($prefix.Length -ge 2 -and $prefix[0] -eq 0xFE -and $prefix[1] -eq 0xFF) {
  $encoding=[Text.Encoding]::BigEndianUnicode
 } elseif ($prefix.Length -ge 3 -and $prefix[0] -eq 0xEF -and $prefix[1] -eq 0xBB -and $prefix[2] -eq 0xBF) {
  $encoding=[Text.UTF8Encoding]::new($false)
 }

 $nl=[Environment]::NewLine
 $commands=@('REM BOOTPRO_STARTUP_V1')
 if ($content -notmatch '(?im)^\s*wpeinit(?:\.exe)?\s*
 Invoke-Dism @('/Unmount-Image',"/MountDir:$mount",'/Commit')
 $mounted=$false
 $completed=$true
 Write-Host "Created BootPro WinPE image: $output"
 Write-Host "Source image preserved: $source"
 Write-Warning 'Test with the exact source ISO and matching ADK before production use.'
} finally {
 if ($mounted) { & dism.exe /Unmount-Image "/MountDir:$mount" /Discard 2>$null | Out-Null }
 Remove-Item -LiteralPath $work -Recurse -Force -ErrorAction SilentlyContinue
 if (-not $completed -and (Test-Path -LiteralPath $output)) { Remove-Item -LiteralPath $output -Force -ErrorAction SilentlyContinue }
}
) { $commands+='wpeinit' }
 $commands+='powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -File X:\Windows\System32\BootPro\winpe-startup.ps1'
 $append=($commands -join $nl)+$nl
 if ($content.Length -gt 0 -and -not $content.EndsWith("`n") -and -not $content.EndsWith("`r")) {
  $append=$nl+$append
 }
 $stream=[IO.File]::Open($startnet,[IO.FileMode]::Append,[IO.FileAccess]::Write,[IO.FileShare]::None)
 try {
  $appendBytes=$encoding.GetBytes($append)
  $stream.Write($appendBytes,0,$appendBytes.Length)
  $stream.Flush($true)
 } finally {
  $stream.Dispose()
 }
 Invoke-Dism @('/Unmount-Image',"/MountDir:$mount",'/Commit')
 $mounted=$false
 $completed=$true
 Write-Host "Created BootPro WinPE image: $output"
 Write-Host "Source image preserved: $source"
 Write-Warning 'Test with the exact source ISO and matching ADK before production use.'
} finally {
 if ($mounted) { & dism.exe /Unmount-Image "/MountDir:$mount" /Discard 2>$null | Out-Null }
 Remove-Item -LiteralPath $work -Recurse -Force -ErrorAction SilentlyContinue
 if (-not $completed -and (Test-Path -LiteralPath $output)) { Remove-Item -LiteralPath $output -Force -ErrorAction SilentlyContinue }
}
