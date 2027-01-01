from __future__ import annotations

from pathlib import PurePosixPath
from .typing import GrubMenuItem


def _grub_quote(value: str) -> str:
    return '"' + value.replace("\\", "\\\\").replace('"', '\\"') + '"'


def render_grub_menu(items: list[GrubMenuItem]) -> str:
    """Render a starter GRUB menu for Linux ISOs supporting loopback boot."""
    lines = [
        "set timeout=10",
        "set default=0",
        "set gfxmode=auto",
        "insmod part_gpt",
        "insmod part_msdos",
        "insmod fat",
        "insmod exfat",
        "insmod ntfs",
        "insmod iso9660",
        "insmod loopback",
        "",
        'menuentry "BootPro: Reboot" { reboot }',
        'menuentry "BootPro: Shutdown" { halt }',
        "",
    ]
    for item in items:
        iso_path = "/" + str(PurePosixPath(item.relative_path))
        lines.extend([
            f"menuentry {_grub_quote(item.title)} {{",
            f"    set isofile={_grub_quote(iso_path)}",
            "    loopback loop $isofile",
            "    echo 'ISO selected. Add a distro-specific kernel/initrd profile for booting.'",
            "}",
            "",
        ])
    return "\n".join(lines)


def save_grub_menu(items: list[GrubMenuItem], destination: str) -> None:
    from pathlib import Path
    path = Path(destination)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(render_grub_menu(items), encoding="utf-8")
