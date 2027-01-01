"""Generate safe GRUB2 Legacy BIOS Windows entries for staged payloads."""
from __future__ import annotations

from dataclasses import dataclass
import re


_HASH_RE = re.compile(r"^[0-9a-f]{16,64}$")


@dataclass(frozen=True)
class BiosWindowsEntry:
    title: str
    iso_sha256: str


def _quote_grub(value: str) -> str:
    safe = "".join(
        " " if ord(char) < 32 or ord(char) == 127 else char
        for char in value
    )
    safe = safe.replace("\\", "\\\\").replace('"', '\\"').replace("$", "\\$")
    return '"' + safe + '"'


def render_bios_windows_entry(entry: BiosWindowsEntry) -> str:
    """Return one BIOS-only GRUB entry that passes local files to wimboot."""
    if not _HASH_RE.fullmatch(entry.iso_sha256):
        raise ValueError("ISO SHA-256 must be a hexadecimal digest")
    folder = f"/BootPro/Images/{entry.iso_sha256[:16]}"
    title = _quote_grub(f"Install {entry.title} (MBR / Legacy BIOS)")
    lines = [
        f"menuentry {title} {{",
        '    if [ "$grub_platform" = "pc" ]; then',
    ]
    identity = entry.title.casefold().replace("_", " ").replace("-", " ")
    if "windows 11" in identity or "win11" in identity.replace(" ", ""):
        lines.extend([
            '        echo "Warning: Windows 11 Legacy BIOS + MBR is not officially supported."',
            "        sleep 5",
        ])
    lines.extend([
        "        linux16 /BootPro/Tools/wimboot",
        "        initrd16 \\",
        f"            newc:bootmgr:{folder}/bootmgr \\",
        f"            newc:BCD:{folder}/BCD \\",
        f"            newc:boot.sdi:{folder}/boot.sdi \\",
        f"            newc:boot.wim:{folder}/boot.wim",
        "    else",
        '        echo "This entry requires Legacy BIOS boot."',
        "        sleep 4",
        "    fi",
        "}",
    ])
    return "\n".join(lines)


def render_bios_windows_menu(entries: list[BiosWindowsEntry]) -> str:
    if not entries:
        raise ValueError("At least one staged Windows payload is required")
    lines = [
        "# BOOTPRO_GENERATED_V1",
        "set timeout=-1",
        "set default=0",
        "insmod part_msdos",
        "insmod fat",
        "insmod ntfs",
        "insmod linux16",
        'if [ "$grub_platform" != "pc" ]; then',
        '    echo "BootPro Legacy BIOS menu loaded outside BIOS mode."',
        "fi",
        'menuentry "Restart to choose GPT / UEFI" {',
        '    echo "Restart and select the UEFI USB boot entry in firmware."',
        "    sleep 6",
        "    reboot",
        "}",
        "",
    ]
    for entry in entries:
        lines.extend([render_bios_windows_entry(entry), ""])
    lines.extend([
        'menuentry "Restart computer" { reboot }',
        'menuentry "Power off computer" { halt }',
        "",
    ])
    return "\n".join(lines)
