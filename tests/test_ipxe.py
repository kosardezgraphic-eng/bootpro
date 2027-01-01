import unittest

from bootpro.boot.ipxe import WindowsPayload, render_ipxe_windows_menu


class IpxeWindowsMenuTests(unittest.TestCase):
    def test_generates_local_only_wimboot_menu(self):
        script = render_ipxe_windows_menu([
            WindowsPayload("Windows 11", "0123456789abcdef" + "0" * 48),
        ])
        self.assertIn("item win1 Install Windows 11 (GPT / UEFI)", script)
        self.assertIn(
            "imgfetch --name BCD file:/BootPro/Images/0123456789abcdef/BCD BCD",
            script,
        )
        self.assertIn("kernel file:/BootPro/Tools/wimboot", script)
        self.assertIn("boot || goto failed", script)
        self.assertNotIn("http://", script.casefold())
        self.assertNotIn("https://", script.casefold())
        self.assertNotIn("dhcp", script.casefold())
        self.assertIn("Restart to choose Legacy BIOS / MBR", script)

    def test_rejects_invalid_iso_digest(self):
        with self.assertRaises(ValueError):
            render_ipxe_windows_menu([WindowsPayload("Windows", "not-a-digest")])

    def test_sanitizes_menu_title_line_breaks(self):
        script = render_ipxe_windows_menu([
            WindowsPayload("Windows\n:reboot\nboot", "a" * 64),
        ])
        self.assertNotIn("\n:reboot\nboot", script)
        self.assertIn("item win1 Install Windows :reboot boot (GPT / UEFI)", script)

    def test_rejects_parent_path_for_wimboot(self):
        with self.assertRaises(ValueError):
            render_ipxe_windows_menu(
                [WindowsPayload("Windows", "b" * 64)],
                wimboot_path="/BootPro/../evil",
            )


if __name__ == "__main__":
    unittest.main()
