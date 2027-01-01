import unittest

from bootpro.boot.grub import render_grub_menu
from bootpro.boot.typing import GrubMenuItem


class GrubMenuSafetyTests(unittest.TestCase):
    def test_grub_menu_reports_firmware_mode(self):
        config = render_grub_menu([])
        self.assertIn('if [ "$grub_platform" = "efi" ]; then', config)
        self.assertIn("set bootpro_firmware_mode=UEFI", config)
        self.assertIn("set bootpro_firmware_mode=Legacy_BIOS", config)

    def test_grub_menu_does_not_attempt_disk_modification(self):
        config = render_grub_menu([]).casefold()
        forbidden = ("parttool", "mkfs", "format", "diskpart", "convert", "clean")
        self.assertFalse(any(token in config for token in forbidden))

    def test_iso_menu_paths_are_quoted(self):
        config = render_grub_menu([
            GrubMenuItem(title="Windows 11", relative_path="ISO/Windows 11.iso")
        ])
        self.assertIn('set isofile="/ISO/Windows 11.iso"', config)
        self.assertIn('menuentry "Windows 11"', config)


if __name__ == "__main__":
    unittest.main()
