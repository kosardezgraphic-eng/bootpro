from io import BytesIO
import tempfile
import unittest
from pathlib import Path

import pycdlib

from bootpro.boot.windows_stage import (
    WindowsBootStageError,
    stage_windows_boot_payload,
)


SECTOR = 2048


def make_iso(path: Path) -> dict[str, bytes]:
    iso = pycdlib.PyCdlib()
    iso.new(interchange_level=3, joliet=3, udf="2.60")
    for iso_dir, udf_dir in (
        ("/BOOT", "/boot"),
        ("/SOURCES", "/sources"),
    ):
        iso.add_directory(iso_path=iso_dir, udf_path=udf_dir)
    expected = {
        "bootmgr": b"MGR",
        "boot/bcd": b"BCD!",
        "boot/boot.sdi": b"SDI!!",
        "sources/boot.wim": b"WIM!!!",
    }
    paths = (
        ("/BOOTMGR.;1", "/bootmgr", "bootmgr"),
        ("/BOOT/BCD;1", "/boot/BCD", "boot/bcd"),
        ("/BOOT/BOOT.SDI;1", "/boot/boot.sdi", "boot/boot.sdi"),
        ("/SOURCES/BOOT.WIM;1", "/sources/boot.wim", "sources/boot.wim"),
    )
    for iso_path, udf_path, key in paths:
        data = expected[key]
        iso.add_fp(BytesIO(data), len(data), iso_path=iso_path, udf_path=udf_path)
    iso.write(str(path))
    iso.close()
    return expected


class WindowsBootStageTests(unittest.TestCase):
    def test_extracts_only_required_files_and_preserves_iso(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            iso = root / "windows.iso"
            expected = make_iso(iso)
            original = iso.read_bytes()
            destination = root / "fat32"
            destination.mkdir()

            result = stage_windows_boot_payload(iso, destination)

            self.assertEqual(iso.read_bytes(), original)
            self.assertEqual(len(result.files), 4)
            self.assertEqual(
                {item.source_path for item in result.files}, set(expected)
            )
            self.assertTrue(result.ipxe_menu.is_file())
            self.assertTrue(result.bios_menu.is_file())
            self.assertIn("BOOTPRO_GENERATED_V1", result.ipxe_menu.read_text())
            self.assertIn("BOOTPRO_GENERATED_V1", result.bios_menu.read_text())
            self.assertIn("item win1 Install windows.iso (GPT / UEFI)", result.ipxe_menu.read_text())
            self.assertIn("linux16 /BootPro/Tools/wimboot", result.bios_menu.read_text())
            self.assertTrue((result.destination_root / "metadata.json").is_file())
            for item in result.files:
                self.assertEqual(item.destination.read_bytes(), expected[item.source_path])
                self.assertEqual(len(item.sha256), 64)

    def test_refuses_to_overwrite_existing_payload_folder(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            iso = root / "windows.iso"
            make_iso(iso)
            destination = root / "fat32"
            destination.mkdir()
            first = stage_windows_boot_payload(iso, destination)
            with self.assertRaises(WindowsBootStageError):
                stage_windows_boot_payload(iso, destination)
            self.assertTrue((first.destination_root / "boot.wim").is_file())


if __name__ == "__main__":
    unittest.main()
