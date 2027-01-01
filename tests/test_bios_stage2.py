from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]


class BiosStageTwoSourceTests(unittest.TestCase):
    def test_bios_menu_has_platform_marker_and_no_disk_writes(self):
        config = (ROOT / "boot" / "bios" / "grub.cfg").read_text(encoding="utf-8")
        self.assertIn('if [ "$grub_platform" = "pc" ]', config)
        self.assertIn("BOOTPRO_STAGE2_BIOS_OK", config)
        self.assertIn("terminal_output console serial", config)
        forbidden = ("diskpart", "mkfs", "format", "parttool", "parted",
                     "fdisk", "sgdisk", "bcdboot", "convert", "clean",
                     "grub-install")
        lowered = config.casefold()
        self.assertFalse(any(word in lowered for word in forbidden))

    def test_build_uses_grub_mkrescue_and_bios_modules(self):
        script = (ROOT / "scripts" / "build-bios.sh").read_text(encoding="utf-8")
        self.assertIn("grub-mkrescue", script)
        self.assertIn("/usr/lib/grub/i386-pc", script)
        self.assertIn("BootPro-BIOS-Stage2.iso", script)

    def test_qemu_test_uses_seabios_cdrom_and_marker(self):
        script = (ROOT / "scripts" / "test-bios-qemu.sh").read_text(encoding="utf-8")
        self.assertIn("qemu-system-x86_64", script)
        self.assertIn("-machine pc", script)
        self.assertIn("-cdrom", script)
        self.assertIn("BOOTPRO_STAGE2_BIOS_OK", script)
        self.assertIn("mktemp -d", script)


if __name__ == "__main__":
    unittest.main()
