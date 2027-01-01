import tempfile
import unittest
from pathlib import Path

from bootpro.boot.windows_stage import (
    WindowsBootStageError,
    stage_windows_boot_payload,
)


SECTOR = 2048


def record(name: bytes, extent: int, size: int, is_dir: bool) -> bytes:
    pad = b"\x00" if len(name) % 2 == 0 else b""
    length = 33 + len(name) + len(pad)
    data = bytearray(length)
    data[0] = length
    data[2:6] = extent.to_bytes(4, "little")
    data[10:14] = size.to_bytes(4, "little")
    data[25] = 2 if is_dir else 0
    data[32] = len(name)
    data[33:33 + len(name)] = name
    return bytes(data)


def directory(extent: int, children) -> bytes:
    raw = record(b"\x00", extent, SECTOR, True)
    raw += record(b"\x01", extent, SECTOR, True)
    for name, child_extent, child_size, is_dir in children:
        raw += record(name.encode("ascii"), child_extent, child_size, is_dir)
    return raw.ljust(SECTOR, b"\x00")


def make_iso(path: Path) -> dict[str, bytes]:
    sectors = [bytearray(SECTOR) for _ in range(40)]
    pvd = sectors[16]
    pvd[0:7] = b"\x01CD001\x01"
    pvd[156:190] = record(b"\x00", 20, SECTOR, True)
    sectors[20][:] = directory(20, [
        ("BOOT", 21, SECTOR, True),
        ("SOURCES", 22, SECTOR, True),
        ("BOOTMGR;1", 25, 3, False),
    ])
    sectors[21][:] = directory(21, [
        ("BCD;1", 26, 4, False),
        ("BOOT.SDI;1", 27, 5, False),
    ])
    sectors[22][:] = directory(22, [
        ("BOOT.WIM;1", 28, 6, False),
    ])
    contents = {
        25: b"MGR",
        26: b"BCD!",
        27: b"SDI!!",
        28: b"WIM!!!",
    }
    for lba, data in contents.items():
        sectors[lba][:len(data)] = data
    path.write_bytes(b"".join(sectors))
    return {
        "bootmgr": b"MGR",
        "boot/bcd": b"BCD!",
        "boot/boot.sdi": b"SDI!!",
        "sources/boot.wim": b"WIM!!!",
    }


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
            self.assertIn("item win1 windows.iso", result.ipxe_menu.read_text())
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
