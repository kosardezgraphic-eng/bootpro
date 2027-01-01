from bootpro.boot.grub import render_grub_menu
from bootpro.boot.typing import GrubMenuItem


def test_grub_menu_reports_firmware_mode():
    config = render_grub_menu([])
    assert 'if [ "$grub_platform" = "efi" ]; then' in config
    assert "set bootpro_firmware_mode=UEFI" in config
    assert "set bootpro_firmware_mode=Legacy_BIOS" in config


def test_grub_menu_does_not_attempt_disk_modification():
    config = render_grub_menu([])
    forbidden = ("parttool", "mkfs", "format", "diskpart", "convert", "clean")
    lowered = config.casefold()
    assert not any(token in lowered for token in forbidden)


def test_iso_menu_paths_are_quoted():
    config = render_grub_menu([
        GrubMenuItem(title="Windows 11", relative_path="ISO/Windows 11.iso")
    ])
    assert 'set isofile="/ISO/Windows 11.iso"' in config
    assert 'menuentry "Windows 11"' in config
