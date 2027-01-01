import hashlib
import tempfile
import unittest
from pathlib import Path

from bootpro.core.ventoy import copy_iso_without_overwrite


class VentoyCopySafetyTests(unittest.TestCase):
    def test_copy_preserves_source_and_never_overwrites_existing_iso(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source_dir = root / "source"
            usb_dir = root / "ventoy"
            source_dir.mkdir()
            usb_dir.mkdir()
            source = source_dir / "Windows 11.iso"
            original = b"test iso bytes" * 100
            source.write_bytes(original)
            existing = usb_dir / source.name
            existing.write_bytes(b"existing file must remain unchanged")

            result = copy_iso_without_overwrite(source, usb_dir)

            self.assertEqual(source.read_bytes(), original)
            self.assertEqual(existing.read_bytes(), b"existing file must remain unchanged")
            self.assertEqual(result.destination.name, "Windows 11 (1).iso")
            self.assertEqual(result.destination.read_bytes(), original)
            self.assertEqual(result.sha256, hashlib.sha256(original).hexdigest())

    def test_copy_creates_new_file_when_name_is_available(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source = root / "source.iso"
            destination = root / "usb"
            destination.mkdir()
            source.write_bytes(b"immutable source")
            result = copy_iso_without_overwrite(source, destination)
            self.assertEqual(result.destination.read_bytes(), source.read_bytes())
            self.assertEqual(result.destination.name, "source.iso")

    def test_rejects_non_iso_source(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source = root / "notes.txt"
            destination = root / "usb"
            destination.mkdir()
            source.write_text("not an iso", encoding="utf-8")
            with self.assertRaises(ValueError):
                copy_iso_without_overwrite(source, destination)


if __name__ == "__main__":
    unittest.main()
