from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]


class UefiStageOneSourceTests(unittest.TestCase):
    def test_removable_media_fallback_path_is_defined_by_build_script(self):
        script = (ROOT / "scripts" / "build-uefi.sh").read_text(encoding="utf-8")
        self.assertIn("EFI/BOOT", script)
        self.assertIn("BOOTX64.EFI", script)
        self.assertIn("--format=x86_64-efi", script)

    def test_stage_one_menu_reports_uefi_and_is_non_destructive(self):
        config = (ROOT / "boot" / "uefi" / "grub.cfg").read_text(encoding="utf-8")
        self.assertIn('if [ "$grub_platform" = "efi" ]', config)
        self.assertIn("BOOTPRO_STAGE1_UEFI_OK", config)
        self.assertIn("terminal_output console serial", config)
        forbidden = ("diskpart", "mkfs", "format", "parttool", "parted",
                     "fdisk", "sgdisk", "bcdboot", "convert", "clean")
        lowered = config.casefold()
        self.assertFalse(any(word in lowered for word in forbidden))

    def test_qemu_test_uses_ovmf_and_usb_removable_device(self):
        script = (ROOT / "scripts" / "test-uefi-qemu.sh").read_text(encoding="utf-8")
        self.assertIn("OVMF_CODE", script)
        self.assertIn("OVMF_VARS", script)
        self.assertIn("usb-storage", script)
        self.assertIn("BOOTPRO_STAGE1_UEFI_OK", script)


if __name__ == "__main__":
    unittest.main()
