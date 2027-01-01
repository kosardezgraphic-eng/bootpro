from __future__ import annotations

from pathlib import PurePosixPath

from .typing import GrubMenuItem


def _grub_quote(value: str) -> str:
    # Filenames are data, never GRUB syntax or variable expansion.
    safe = "".join(" " if ord(char) < 32 or ord(char) == 127 else char for char in value)
    safe = safe.replace("\\", "\\\\").replace('"', '\\"').replace("$", "\\$")
    return '"' + safe + '"'


def render_grub_menu(items: list[GrubMenuItem]) -> str:
    """Render the BootPro starter menu and report the firmware mode used to boot GRUB.

    GRUB cannot switch the machine between UEFI and Legacy BIOS. The mode is
    determined by the firmware boot path used to start this USB device.
    """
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
        "# Firmware mode is detected from the GRUB platform, not selected by changing the USB.",
        'if [ "$grub_platform" = "efi" ]; then',
        "    set bootpro_firmware_mode=UEFI",
        "else",
        "    set bootpro_firmware_mode=Legacy_BIOS",
        "fi",
        "",
        'menuentry "BootPro: Firmware mode" {',
        '    echo "BootPro was started in: $bootpro_firmware_mode"',
        '    echo "GPT Windows installation requires UEFI boot."',
        '    echo "MBR/Legacy Windows installation requires Legacy BIOS boot."',
        '    echo "Windows 11 official installation requires UEFI + GPT."',
        "    sleep 8",
        "}",
        "",
        'if [ "$grub_platform" = "efi" ]; then',
        '    menuentry "BootPro: Enter UEFI Firmware Settings" {',
        "        fwsetup",
        "    }",
        "fi",
        "",
        'menuentry "BootPro: Reboot" { reboot }',
        'menuentry "BootPro: Shutdown" { halt }',
        "",
    ]
    for item in items:
        iso_path = "/" + str(PurePosixPath(item.relative_path))
        identity = f"{item.title} {item.relative_path}".casefold()
        is_windows = any(token in identity for token in ("windows", "win10", "win11", "winpe"))
        lines.append(f"menuentry {_grub_quote(item.title)} {{")
        if is_windows:
            lines.extend([
                '    echo "Windows ISO selected."',
                '    echo "The Windows Setup boot backend is not installed in this build."',
                '    echo "No ISO, USB, or target disk has been modified."',
                "    sleep 10",
            ])
        else:
            lines.extend([
                f"    set isofile={_grub_quote(iso_path)}",
                "    loopback loop $isofile",
                "    echo 'ISO preview only. A compatible OS-specific boot profile is required.'",
            ])
        lines.extend(["}", ""])
    return "\n".join(lines)


def save_grub_menu(items: list[GrubMenuItem], destination: str) -> None:
    from pathlib import Path

    path = Path(destination)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(render_grub_menu(items), encoding="utf-8")
