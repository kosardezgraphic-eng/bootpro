from io import BytesIO
import tempfile
import unittest
from pathlib import Path

import pycdlib

from bootpro.boot.windows_iso import IsoInspectionError, inspect_windows_iso

SECTOR = 2048


def _record(name: bytes, extent: int, size: int, is_dir: bool) -> bytes:
    pad = b"\x00" if len(name) % 2 == 0 else b""
    length = 33 + len(name) + len(pad)
    data = bytearray(length)
    data[0] = length
    data[2:6] = extent.to_bytes(4, "little")
    data[10:14] = size.to_bytes(4, "little")
    data[25] = 2 if is_dir else 0
    data[28:30] = (1).to_bytes(2, "little")
    data[30:32] = (1).to_bytes(2, "little")
    data[32] = len(name)
    data[33:33 + len(name)] = name
    return bytes(data)


def _directory(extent: int, parent: int, children) -> bytes:
    raw = bytearray()
    raw += _record(b"\x00", extent, SECTOR, True)
    raw += _record(b"\x01", parent, SECTOR, True)
    for name, child_extent, child_size, is_dir in children:
        raw += _record(name.encode("ascii"), child_extent, child_size, is_dir)
    return bytes(raw).ljust(SECTOR, b"\x00")


def _make_iso(path: Path) -> None:
    iso = pycdlib.PyCdlib()
    iso.new(interchange_level=3, joliet=3, udf="2.60")
    for iso_dir, udf_dir in (
        ("/BOOT", "/boot"),
        ("/SOURCES", "/sources"),
        ("/EFI", "/efi"),
        ("/EFI/BOOT", "/efi/boot"),
    ):
        iso.add_directory(iso_path=iso_dir, udf_path=udf_dir)
    files = (
        ("/BOOTMGR.;1", "/bootmgr", b"MGR"),
        ("/BOOT/BCD;1", "/boot/BCD", b"BCD!"),
        ("/BOOT/BOOT.SDI;1", "/boot/boot.sdi", b"SDI!!"),
        ("/SOURCES/BOOT.WIM;1", "/sources/boot.wim", b"WIM!!!"),
        ("/EFI/BOOT/BOOTX64.EFI;1", "/efi/boot/bootx64.efi", b"EFI"),
    )
    for iso_path, udf_path, data in files:
        iso.add_fp(BytesIO(data), len(data), iso_path=iso_path, udf_path=udf_path)
    iso.write(str(path))
    iso.close()


class WindowsIsoInspectionTests(unittest.TestCase):
    def test_detects_windows_installer_and_boot_catalog_entries(self):
        with tempfile.TemporaryDirectory() as temp:
            image = Path(temp) / "windows.iso"
            _make_iso(image)
            before = image.read_bytes()
            report = inspect_windows_iso(image)
            self.assertTrue(report.is_windows_installer)
            self.assertFalse(report.uefi_x64_ready)
            self.assertFalse(report.legacy_bios_ready)
            self.assertTrue(report.udf)
            self.assertTrue(any('UDF' in note for note in report.notes))
            self.assertTrue(report.boot_bcd)
            self.assertTrue(report.boot_sdi)
            self.assertEqual(image.read_bytes(), before)
            self.assertEqual(len(report.sha256), 64)

    def test_rejects_non_iso_file(self):
        with tempfile.TemporaryDirectory() as temp:
            image = Path(temp) / "bad.iso"
            image.write_bytes(b"not an ISO" * 1000)
            with self.assertRaises(IsoInspectionError):
                inspect_windows_iso(image)

    def test_missing_file_is_reported(self):
        with self.assertRaises(IsoInspectionError):
            inspect_windows_iso("/this/path/does/not/exist.iso")


if __name__ == "__main__":
    unittest.main()
