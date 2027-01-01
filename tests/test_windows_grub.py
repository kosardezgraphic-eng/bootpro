import unittest

from bootpro.boot.windows_grub import (
    BiosWindowsEntry,
    render_bios_windows_entry,
    render_bios_windows_menu,
)


class BiosWindowsMenuTests(unittest.TestCase):
    def test_generates_legacy_wimboot_handoff(self):
        entry = BiosWindowsEntry("Windows 11", "0123456789abcdef" + "0" * 48)
        config = render_bios_windows_entry(entry)
        self.assertIn('if [ "$grub_platform" = "pc" ]; then', config)
        self.assertIn("linux16 /BootPro/Tools/wimboot", config)
        self.assertIn("newc:BCD:/BootPro/Images/0123456789abcdef/BCD", config)
        self.assertIn("newc:boot.wim:", config)
        self.assertIn("not officially supported", config)
        self.assertNotIn("diskpart", config.casefold())
        self.assertNotIn("format", config.casefold())

    def test_menu_contains_all_entries(self):
        config = render_bios_windows_menu([
            BiosWindowsEntry("Windows 10", "a" * 64),
            BiosWindowsEntry("Windows 11", "b" * 64),
        ])
        self.assertIn('menuentry "Install Windows 10 (MBR / Legacy BIOS)"', config)
        self.assertIn('menuentry "Install Windows 11 (MBR / Legacy BIOS)"', config)
        self.assertIn("insmod linux16", config)
        self.assertIn("Restart to choose GPT / UEFI", config)

    def test_rejects_invalid_digest(self):
        with self.assertRaises(ValueError):
            render_bios_windows_entry(BiosWindowsEntry("Windows", "invalid"))

    def test_escapes_title_data(self):
        config = render_bios_windows_entry(
            BiosWindowsEntry('Win "$prefix"\nboot', "c" * 64)
        )
        self.assertIn(r'\"', config)
        self.assertIn(r'\$prefix', config)
        self.assertNotIn("\nboot\n", config)


if __name__ == "__main__":
    unittest.main()
