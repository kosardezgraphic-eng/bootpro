from __future__ import annotations

import json
import platform
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class DiskInfo:
    device: str
    name: str
    size_bytes: int
    removable: bool
    detail: str = ""

    @property
    def size_gib(self) -> float:
        return self.size_bytes / (1024 ** 3)


@dataclass(frozen=True)
class BootPartition:
    disk_device: str
    disk_name: str
    device: str
    mountpoint: Path
    label: str
    filesystem: str
    size_bytes: int

    @property
    def size_gib(self) -> float:
        return self.size_bytes / (1024 ** 3)


def _mountpoint(value) -> str | None:
    if isinstance(value, list):
        value = next((item for item in value if item), None)
    return str(value) if value else None


def list_removable_disks() -> list[DiskInfo]:
    """Read-only inventory. Never modifies or mounts a disk."""
    system = platform.system()
    if system == "Linux":
        if not shutil.which("lsblk"):
            return []
        result = subprocess.run(
            ["lsblk", "-J", "-b", "-o", "NAME,PATH,SIZE,RM,TRAN,MODEL,TYPE"],
            check=True, capture_output=True, text=True, timeout=10,
        )
        payload = json.loads(result.stdout)
        found: list[DiskInfo] = []
        for disk in payload.get("blockdevices", []):
            if disk.get("type") == "disk" and (
                disk.get("rm") in (1, "1", True)
                or str(disk.get("tran") or "").casefold() == "usb"
            ):
                found.append(DiskInfo(
                    device=disk.get("path") or f"/dev/{disk['name']}",
                    name=(disk.get("model") or disk.get("name") or "USB").strip(),
                    size_bytes=int(disk.get("size") or 0),
                    removable=True,
                ))
        return found
    if system == "Windows":
        command = [
            "powershell", "-NoProfile", "-NonInteractive", "-Command",
            "Get-Disk | Where-Object BusType -eq 'USB' | "
            "Select-Object Number,FriendlyName,Size,BusType | ConvertTo-Json -Compress",
        ]
        result = subprocess.run(command, check=True, capture_output=True, text=True, timeout=15)
        data = json.loads(result.stdout or "[]")
        if isinstance(data, dict):
            data = [data]
        return [
            DiskInfo(
                device=f"\\\\.\\PhysicalDrive{item['Number']}",
                name=item.get("FriendlyName") or "USB",
                size_bytes=int(item.get("Size") or 0),
                removable=True,
                detail="USB",
            )
            for item in data
        ]
    return []


def list_removable_partitions() -> list[BootPartition]:
    """List mounted partitions on removable USB disks using read-only queries."""
    system = platform.system()
    found: list[BootPartition] = []
    if system == "Linux":
        if not shutil.which("lsblk"):
            return []
        result = subprocess.run(
            ["lsblk", "-J", "-b", "-o",
             "PATH,TYPE,RM,TRAN,SIZE,MOUNTPOINT,LABEL,FSTYPE,MODEL"],
            check=True, capture_output=True, text=True, timeout=15,
        )
        payload = json.loads(result.stdout or "{}")
        for disk in payload.get("blockdevices", []):
            if disk.get("type") != "disk":
                continue
            removable = (
                disk.get("rm") in (1, "1", True)
                or str(disk.get("tran") or "").casefold() == "usb"
            )
            if not removable:
                continue
            for part in disk.get("children") or []:
                mount = _mountpoint(part.get("mountpoint"))
                if part.get("type") != "part" or not mount:
                    continue
                found.append(BootPartition(
                    disk_device=str(disk.get("path") or ""),
                    disk_name=str(disk.get("model") or disk.get("name") or "USB").strip(),
                    device=str(part.get("path") or ""),
                    mountpoint=Path(mount),
                    label=str(part.get("label") or ""),
                    filesystem=str(part.get("fstype") or ""),
                    size_bytes=int(part.get("size") or 0),
                ))
        return found

    if system == "Windows":
        script = (
            "Get-Partition | Where-Object { $_.DriveLetter } | ForEach-Object { "
            "$p = $_; $d = Get-Disk -Number $p.DiskNumber; "
            "if ($d.BusType -eq 'USB') { "
            "$v = Get-Volume -DriveLetter $p.DriveLetter -ErrorAction SilentlyContinue; "
            "if ($v) { [PSCustomObject]@{ DiskDevice=('PhysicalDrive' + $p.DiskNumber); "
            "DiskName=$d.FriendlyName; Device=($p.DriveLetter + ':'); "
            "Mountpoint=($p.DriveLetter + ':\\\\'); Label=$v.FileSystemLabel; "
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
            found.append(BootPartition(
                disk_device=str(item.get("DiskDevice") or ""),
                disk_name=str(item.get("DiskName") or "USB"),
                device=str(item.get("Device") or ""),
                mountpoint=Path(mount),
                label=str(item.get("Label") or ""),
                filesystem=str(item.get("Filesystem") or ""),
                size_bytes=int(item.get("SizeBytes") or 0),
            ))
        return found
    return []
