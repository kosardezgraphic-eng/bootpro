"""Generate local-only iPXE menus for Windows PE payloads on FAT32."""
from __future__ import annotations

from dataclasses import dataclass
import re
from pathlib import PurePosixPath


_HASH_RE = re.compile(r"^[0-9a-f]{16,64}$")
_SAFE_PATH_RE = re.compile(r"^/[A-Za-z0-9._/-]+$")


@dataclass(frozen=True)
class WindowsPayload:
    title: str
    iso_sha256: str


def _safe_title(value: str) -> str:
    # iPXE menu labels are plain text. Remove line breaks and control chars so
    # metadata from an ISO filename can never inject iPXE commands.
    cleaned = "".join(
        " " if ord(char) < 32 or ord(char) == 127 else char
        for char in value
    )
    cleaned = cleaned.replace("$", "_").replace("{", "_").replace("}", "_")
    return " ".join(cleaned.split())[:100] or "Windows installer"


def render_ipxe_windows_menu(
    payloads: list[WindowsPayload],
    *,
    wimboot_path: str = "/BootPro/Tools/wimboot",
) -> str:
    """Render a local-file-only iPXE menu; no network commands are emitted."""
    if not payloads:
        raise ValueError("At least one staged Windows payload is required")
    if (
        not _SAFE_PATH_RE.fullmatch(wimboot_path)
        or ".." in PurePosixPath(wimboot_path).parts
    ):
        raise ValueError("wimboot path must be an absolute path on the FAT32 volume")

    lines = [
        "#!ipxe",
        "# BOOTPRO_GENERATED_V1",
        "set menu-timeout 0",
        ":start",
        "menu BootPro - Windows installation (GPT / UEFI)",
    ]
    for index, payload in enumerate(payloads, start=1):
        if not _HASH_RE.fullmatch(payload.iso_sha256):
            raise ValueError("ISO SHA-256 must be a hexadecimal digest")
        key = f"win{index}"
        title = _safe_title(payload.title)
        lines.append(f"item {key} Install {title} (GPT / UEFI)")
    lines.extend([
        "item legacy Restart to choose Legacy BIOS / MBR",
        "item reboot Restart computer",
        "choose --timeout ${menu-timeout} selected || goto reboot",
        "goto ${selected}",
        "",
        ":legacy",
        'echo This session was started in UEFI mode.',
        'echo To install using MBR, restart and select the non-UEFI USB entry.',
        "sleep 8",
        "reboot",
        "",
    ])

    for index, payload in enumerate(payloads, start=1):
        key = f"win{index}"
        folder = f"/BootPro/Images/{payload.iso_sha256[:16]}"
        lines.extend([
            f":{key}",
            f"imgfetch --name bootmgr file:{folder}/bootmgr bootmgr || goto failed",
            f"imgfetch --name BCD file:{folder}/BCD BCD || goto failed",
            f"imgfetch --name boot.sdi file:{folder}/boot.sdi boot.sdi || goto failed",
            f"imgfetch --name boot.wim file:{folder}/boot.wim boot.wim || goto failed",
            f"kernel file:{wimboot_path} || goto failed",
            "boot || goto failed",
            "",
        ])
    lines.extend([
        ":reboot",
        "reboot",
        ":failed",
        "echo BootPro could not load the local Windows boot payload.",
        "echo Check that the selected FAT32 partition contains all staged files.",
        "shell",
        "",
    ])
    return "\n".join(lines)


def save_ipxe_windows_menu(
    payloads: list[WindowsPayload], destination: str
) -> None:
    from pathlib import Path

    path = Path(destination)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(render_ipxe_windows_menu(payloads), encoding="utf-8")
