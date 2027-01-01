from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]


class BootComponentStagingTests(unittest.TestCase):
    def test_grub_builds_include_udf_and_loopback_readers(self):
        for relative in ("scripts/build-uefi.sh", "scripts/build-bios.sh"):
            script = (ROOT / relative).read_text(encoding="utf-8")
            self.assertIn("udf", script)
            self.assertIn("iso9660", script)
            self.assertIn("loopback", script)

    def test_uefi_ipxe_binary_is_installed_at_the_path_grub_uses(self):
        build = (ROOT / "scripts/build-ipxe-uefi.sh").read_text(encoding="utf-8")
        grub = (ROOT / "boot/uefi/grub.cfg").read_text(encoding="utf-8")
        self.assertIn('USB_TOOLS="$ROOT/build/uefi/BootPro/Tools"', build)
        self.assertIn('"$USB_TOOLS/ipxe.efi"', build)
        self.assertIn("/BootPro/Tools/ipxe.efi", grub)

    def test_pinned_wimboot_source_is_built_and_staged_for_both_firmware_paths(self):
        script = (ROOT / "scripts/fetch-wimboot.sh").read_text(encoding="utf-8")
        self.assertIn('"$UEFI_TOOLS/wimboot"', script)
        self.assertIn('"$BIOS_TOOLS/wimboot"', script)
        self.assertIn("WIMBOOT_COMMIT=", script)
        self.assertIn("codeload.github.com/ipxe/wimboot/tar.gz/$WIMBOOT_COMMIT", script)
        self.assertIn("make -j2 -C \"$SOURCE_DIR/src\" wimboot.x86_64.efi", script)
        self.assertIn("binary sha256: $BINARY_SHA256", script)

    def test_uefi_qemu_script_checks_grub_to_ipxe_local_file_handoff(self):
        script = (ROOT / "scripts/test-uefi-ipxe-qemu.sh").read_text(encoding="utf-8")
        self.assertIn("OVMF_CODE", script)
        self.assertIn("BOOTPRO_IPXE_LOCAL_MENU_OK", script)
        self.assertIn("BOOTPRO_IPXE_LOCAL_FILE_OK", script)
        self.assertIn("BOOTPRO_IPXE_LOCAL_FILE_FAILED", script)
        self.assertIn("local-test.txt", script)

    def test_ipxe_menu_uses_firmware_local_files_and_wimboot(self):
        menu = (ROOT / "src/bootpro/boot/ipxe.py").read_text(encoding="utf-8")
        self.assertIn("file:{folder}/boot.wim", menu)
        self.assertIn("file:{wimboot_path}", menu)
        self.assertIn("kernel file:", menu)

    def test_direct_iso_decision_does_not_claim_windows_boot_success(self):
        doc = (ROOT / "docs/architecture-decision-direct-iso.md").read_text(encoding="utf-8")
        self.assertIn("not a supported handoff", doc)
        self.assertIn("This is not proof of Windows Setup boot", doc)
        self.assertIn("original ISO remains unchanged", doc)


if __name__ == "__main__":
    unittest.main()
