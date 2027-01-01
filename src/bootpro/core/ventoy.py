"""Safe management of an already-installed Ventoy data partition.

BootPro does not install or update Ventoy. This module only discovers mounted
USB partitions read-only and copies ISO files without overwriting existing files.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import hashlib
import json
import platform
import shutil
import subprocess


@dataclass(frozen=True)
class VentoyPartition:
    disk_device: str
    mountpoint: Path
    label: str
    filesystem: str
    size_bytes: int


@dataclass(frozen=True)
class IsoCopyResult:
    destination: Path
    size_bytes: int
    sha256: str


def _mountpoint(value) -> str | None:
    if isinstance(value, list):
        value = next((item for item in value if item), None)
    return str(value) if value else None


def list_ventoy_partitions() -> list[VentoyPartition]:
    """Find mounted Ventoy data volumes. All discovery commands are read-only."""
    system = platform.system()
    partitions: list[VentoyPartition] = []

    if system == "Linux":
        if not shutil.which("lsblk"):
            return []
        result = subprocess.run(
            ["lsblk", "-J", "-b", "-o",
             "PATH,TYPE,RM,TRAN,SIZE,MOUNTPOINT,LABEL,FSTYPE"],
            check=True, capture_output=True, text=True, timeout=15,
        )
        payload = json.loads(result.stdout or "{}")
        for disk in payload.get("blockdevices", []):
            if disk.get("type") != "disk" or not (disk.get("rm") in (1, "1", True) or str(disk.get("tran") or "").casefold() == "usb"):
                continue
            for part in disk.get("children") or []:
                mount = _mountpoint(part.get("mountpoint"))
                if part.get("type") != "part" or not mount:
                    continue
                label = str(part.get("label") or "")
                mount_path = Path(mount)
                has_marker = (mount_path / "ventoy").is_dir()
                if label.casefold() == "ventoy" or has_marker:
                    partitions.append(VentoyPartition(
                        disk_device=str(disk.get("path") or ""),
                        mountpoint=mount_path,
                        label=label,
                        filesystem=str(part.get("fstype") or ""),
                        size_bytes=int(part.get("size") or 0),
                    ))
        return partitions

    if system == "Windows":
        script = (
            "Get-Partition | Where-Object { $_.DriveLetter } | ForEach-Object { "
            "$p = $_; $d = Get-Disk -Number $p.DiskNumber; "
            "if ($d.BusType -eq 'USB') { "
            "$v = Get-Volume -DriveLetter $p.DriveLetter -ErrorAction SilentlyContinue; "
            "if ($v) { [PSCustomObject]@{ DiskDevice=('PhysicalDrive' + $p.DiskNumber); "
            "Mountpoint=($p.DriveLetter + ':\\'); Label=$v.FileSystemLabel; "
            "Filesystem=$v.FileSystem; SizeBytes=$v.Size } } } } | ConvertTo-Json -Compress"
        )
        result = subprocess.run(
            ["powershell", "-NoProfile", "-NonInteractive", "-Command", script],
            check=True, capture_output=True, text=True, timeout=20,
        )
        data = json.loads(result.stdout or "[]")
        if isinstance(data, dict):
            data = [data]
        for item in data:
            mount = _mountpoint(item.get("Mountpoint"))
            if not mount:
                continue
            label = str(item.get("Label") or "")
            mount_path = Path(mount)
            has_marker = (mount_path / "ventoy").is_dir()
            if label.casefold() == "ventoy" or has_marker:
                partitions.append(VentoyPartition(
                    disk_device=str(item.get("DiskDevice") or ""),
                    mountpoint=mount_path,
                    label=label,
                    filesystem=str(item.get("Filesystem") or ""),
                    size_bytes=int(item.get("SizeBytes") or 0),
                ))
        return partitions

    return []


def copy_iso_without_overwrite(source: str | Path, destination_root: str | Path) -> IsoCopyResult:
    """Copy one ISO to an existing mounted volume without replacing any file."""
    source_path = Path(source).expanduser().resolve(strict=True)
    root = Path(destination_root).expanduser().resolve(strict=True)
    if not source_path.is_file() or source_path.suffix.casefold() != ".iso":
        raise ValueError("Source must be an existing ISO file")
    if not root.is_dir():
        raise ValueError("Destination must be an existing mounted directory")
    if source_path.parent == root:
        raise ValueError("Source ISO is already in the destination directory")

    def next_available_name() -> Path:
        candidate = root / source_path.name
        index = 1
        while candidate.exists():
            candidate = root / f"{source_path.stem} ({index}){source_path.suffix}"
            index += 1
        return candidate

    candidate = next_available_name()
    partial = root / f".{candidate.name}.bootpro-partial"
    partial_index = 1
    while partial.exists():
        partial = root / f".{candidate.name}.bootpro-partial-{partial_index}"
        partial_index += 1

    source_stat_before = source_path.stat()
    if source_stat_before.st_size > shutil.disk_usage(root).free:
        raise OSError("Not enough free space on the selected Ventoy partition")
    digest = hashlib.sha256()
    copied = 0
    created_partial = False
    try:
        # The temporary file has no .iso suffix, so an interrupted copy will
        # not be presented by the multiboot menu as an installer image.
        with source_path.open("rb") as src, partial.open("xb") as dst:
            created_partial = True
            for chunk in iter(lambda: src.read(1024 * 1024), b""):
                dst.write(chunk)
                digest.update(chunk)
                copied += len(chunk)
            dst.flush()
            try:
                import os
                os.fsync(dst.fileno())
            except OSError:
                pass

        copy_digest = digest.hexdigest()
        verify_digest = hashlib.sha256()
        verified_bytes = 0
        with partial.open("rb") as check:
            for chunk in iter(lambda: check.read(1024 * 1024), b""):
                verify_digest.update(chunk)
                verified_bytes += len(chunk)
        if verified_bytes != copied or verify_digest.hexdigest() != copy_digest:
            raise OSError("Copied ISO failed SHA-256 read-back verification")

        source_stat_after = source_path.stat()
        if (
            source_stat_before.st_size != source_stat_after.st_size
            or source_stat_before.st_mtime_ns != source_stat_after.st_mtime_ns
            or copied != source_stat_before.st_size
        ):
            raise OSError("Source ISO changed while it was being copied")

        # Re-check before finalizing. Existing ISO files are never replaced.
        if candidate.exists():
            candidate = next_available_name()
        partial.rename(candidate)
        created_partial = False
        return IsoCopyResult(candidate, copied, copy_digest)
    except Exception:
        if created_partial:
            try:
                partial.unlink(missing_ok=True)
            except OSError:
                pass
        raise
