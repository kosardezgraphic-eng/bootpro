import tempfile
import unittest
from pathlib import Path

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
    sectors = [bytearray(SECTOR) for _ in range(32)]
    pvd = sectors[16]
    pvd[0] = 1
    pvd[1:6] = b"CD001"
    pvd[6] = 1
    pvd[156:190] = _record(b"\x00", 20, SECTOR, True)
    br = sectors[17]
    br[0] = 0
    br[1:6] = b"CD001"
    br[6] = 1
    br[7:30] = b"EL TORITO SPECIFICATION"
    br[71:75] = (19).to_bytes(4, "little")
    sectors[18][0] = 255
    sectors[18][1:6] = b"CD001"
    sectors[18][6] = 1
    catalog = sectors[19]
    validation = bytearray(32)
    validation[0] = 1
    validation[30:32] = b"\x55\xaa"
    total = sum(
        int.from_bytes(validation[i:i + 2], "little")
        for i in range(0, 32, 2)
    ) & 0xFFFF
    validation[28:30] = ((-total) & 0xFFFF).to_bytes(2, "little")
    catalog[:32] = validation
    catalog[32] = 0x88
    catalog[64] = 0x91
    catalog[65] = 0xEF
    catalog[66:68] = (1).to_bytes(2, "little")
    catalog[96] = 0x88

    sectors[20][:] = _directory(20, 20, [
        ("BOOT", 21, SECTOR, True),
        ("SOURCES", 22, SECTOR, True),
        ("EFI", 23, SECTOR, True),
        ("BOOTMGR;1", 25, 1, False),
    ])
    sectors[21][:] = _directory(21, 20, [("BCD;1", 26, 1, False), ("BOOT.SDI;1", 29, 1, False)])
    sectors[22][:] = _directory(22, 20, [("BOOT.WIM;1", 27, 1, False)])
    sectors[23][:] = _directory(23, 20, [("BOOT", 24, SECTOR, True)])
    sectors[24][:] = _directory(24, 23, [("BOOTX64.EFI;1", 28, 1, False)])
    for idx in (25, 26, 27, 28, 29):
        sectors[idx][:1] = b"X"
    path.write_bytes(b"".join(sectors))


class WindowsIsoInspectionTests(unittest.TestCase):
    def test_detects_windows_installer_and_boot_catalog_entries(self):
        with tempfile.TemporaryDirectory() as temp:
            image = Path(temp) / "windows.iso"
            _make_iso(image)
            before = image.read_bytes()
            report = inspect_windows_iso(image)
            self.assertTrue(report.is_windows_installer)
            self.assertTrue(report.uefi_x64_ready)
            self.assertTrue(report.legacy_bios_ready)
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
