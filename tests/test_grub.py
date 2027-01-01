import unittest

from bootpro.boot.grub import render_grub_menu
from bootpro.boot.typing import GrubMenuItem


class GrubMenuSafetyTests(unittest.TestCase):
    def test_grub_menu_reports_firmware_mode(self):
        config = render_grub_menu([])
        self.assertIn('if [ "$grub_platform" = "efi" ]; then', config)
        self.assertIn("set bootpro_firmware_mode=UEFI", config)
        self.assertIn("set bootpro_firmware_mode=Legacy_BIOS", config)
        self.assertIn("Windows 11 official installation requires UEFI + GPT.", config)

    def test_grub_menu_does_not_attempt_disk_modification(self):
        config = render_grub_menu([]).casefold()
        forbidden = ("parttool", "mkfs", "format", "diskpart", "convert", "clean")
        self.assertFalse(any(token in config for token in forbidden))

    def test_windows_iso_is_not_misrepresented_as_bootable(self):
        config = render_grub_menu([
            GrubMenuItem(title="Windows 11", relative_path="ISO/Windows 11.iso")
        ])
        self.assertIn("Windows Setup boot backend is not installed", config)
        self.assertNotIn("loopback loop $isofile", config)

    def test_non_windows_iso_menu_paths_are_quoted(self):
        config = render_grub_menu([
            GrubMenuItem(title="Ubuntu", relative_path="ISO/Linux Distro.iso")
        ])
        self.assertIn('set isofile="/ISO/Linux Distro.iso"', config)
        self.assertIn('menuentry "Ubuntu"', config)

    def test_grub_menu_escapes_variable_expansion_and_control_chars(self):
        config = render_grub_menu([
            GrubMenuItem(title="Linux $prefix\nEdition", relative_path="ISO/$prefix.iso")
        ])
        self.assertIn('menuentry "Linux \\$prefix Edition"', config)
        self.assertIn('set isofile="/ISO/\\$prefix.iso"', config)


if __name__ == "__main__":
    unittest.main()
