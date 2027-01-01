import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from bootpro.core.disks import BootPartition
from bootpro.core.usb_updater import UsbUpdateError, update_usb_boot_components


def _partition(root: Path, filesystem: str = "vfat") -> BootPartition:
    return BootPartition(
        disk_device="/dev/sdb",
        disk_name="Test USB",
        device="/dev/sdb1",
        mountpoint=root,
        label="BOOTPRO",
        filesystem=filesystem,
        size_bytes=1024 * 1024 * 1024,
    )


def _artifact(root: Path) -> None:
    for relative, content in (
        ("EFI/BOOT/BOOTX64.EFI", b"grub-efi-new"),
        ("BootPro/Tools/ipxe.efi", b"ipxe-new"),
        ("BootPro/Tools/wimboot", b"wimboot-new"),
    ):
        path = root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)


class UsbUpdaterTests(unittest.TestCase):
    def test_updates_only_allowlisted_boot_files_and_preserves_iso_data(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            usb = root / "usb"
            package = root / "package"
            (usb / "ISO").mkdir(parents=True)
            (usb / "ISO" / "Windows11.iso").write_bytes(b"original-iso")
            (usb / "UserData").mkdir()
            (usb / "UserData" / "keep.txt").write_text("keep")
            (usb / "BootPro" / "Tools").mkdir(parents=True)
            (usb / "BootPro" / "Tools" / "wimboot").write_bytes(b"old-wimboot")
            _artifact(package)

            selected = _partition(usb)
            with patch('bootpro.core.usb_updater.list_removable_partitions', return_value=[selected]):
                result = update_usb_boot_components(selected, package)

            self.assertEqual(len(result.files), 3)
            self.assertEqual((usb / "ISO" / "Windows11.iso").read_bytes(), b"original-iso")
            self.assertEqual((usb / "UserData" / "keep.txt").read_text(), "keep")
            self.assertEqual((usb / "BootPro" / "Tools" / "wimboot").read_bytes(), b"wimboot-new")
            self.assertEqual((usb / "BootPro" / "Tools" / "ipxe.efi").read_bytes(), b"ipxe-new")
            self.assertEqual((usb / "EFI" / "BOOT" / "BOOTX64.EFI").read_bytes(), b"grub-efi-new")
            self.assertFalse(any(usb.rglob("*.bootpro-update")))

    def test_refuses_non_fat32_partition(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            usb = root / "usb"
            usb.mkdir()
            package = root / "package"
            _artifact(package)
            with self.assertRaises(UsbUpdateError):
                update_usb_boot_components(_partition(usb, "ntfs"), package)

    def test_refuses_missing_component_before_writing(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            usb = root / "usb"
            usb.mkdir()
            package = root / "package"
            (package / "EFI" / "BOOT").mkdir(parents=True)
            (package / "EFI" / "BOOT" / "BOOTX64.EFI").write_bytes(b"efi")
            selected = _partition(usb)
            with patch('bootpro.core.usb_updater.list_removable_partitions', return_value=[selected]):
                with self.assertRaises(UsbUpdateError):
                    update_usb_boot_components(selected, package)
            self.assertFalse((usb / "EFI").exists())


if __name__ == "__main__":
    unittest.main()
