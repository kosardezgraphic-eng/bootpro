from __future__ import annotations

import json
import platform
import shutil
import subprocess
from dataclasses import dataclass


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


def list_removable_disks() -> list[DiskInfo]:
    """Read-only inventory. Never modifies or mounts a disk."""
    system = platform.system()
    if system == "Linux":
        if not shutil.which("lsblk"):
            return []
        result = subprocess.run(
            ["lsblk", "-J", "-b", "-o", "NAME,PATH,SIZE,RM,MODEL,TYPE"],
            check=True, capture_output=True, text=True, timeout=10,
        )
        payload = json.loads(result.stdout)
        found: list[DiskInfo] = []
        for disk in payload.get("blockdevices", []):
            if disk.get("type") == "disk" and (disk.get("rm") in (1, "1", True)):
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
