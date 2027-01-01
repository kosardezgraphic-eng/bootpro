import hashlib
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch, Mock
import json

from bootpro.core.ventoy import copy_iso_without_overwrite, list_ventoy_partitions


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
            self.assertFalse(any("bootpro-partial" in item.name for item in usb_dir.iterdir()))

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

    def test_linux_discovery_is_read_only_and_filters_ventoy_label(self):
        payload = {
            "blockdevices": [{
                "path": "/dev/sdb", "type": "disk", "rm": 1, "tran": "usb",
                "children": [{
                    "path": "/dev/sdb1", "type": "part", "size": 1234,
                    "mountpoint": "/media/ventoy", "label": "Ventoy", "fstype": "exfat",
                }, {
                    "path": "/dev/sdb2", "type": "part", "size": 32,
                    "mountpoint": "/media/efi", "label": "VTOYEFI", "fstype": "vfat",
                }],
            }, {
                "path": "/dev/sdc", "type": "disk", "rm": 0, "tran": "usb",
                "children": [{
                    "path": "/dev/sdc1", "type": "part", "size": 2345,
                    "mountpoint": "/media/external-ventoy", "label": "Ventoy", "fstype": "exfat",
                }],
            }]
        }
        completed = Mock(stdout=json.dumps(payload))
        with patch("bootpro.core.ventoy.platform.system", return_value="Linux"), \
             patch("bootpro.core.ventoy.shutil.which", return_value="/usr/bin/lsblk"), \
             patch("bootpro.core.ventoy.subprocess.run", return_value=completed) as run:
            found = list_ventoy_partitions()
        self.assertEqual(len(found), 2)
        self.assertEqual(found[0].disk_device, "/dev/sdb")
        self.assertEqual(found[0].label, "Ventoy")
        self.assertEqual(found[1].disk_device, "/dev/sdc")
        command = run.call_args.args[0]
        self.assertEqual(command[0], "lsblk")
        self.assertNotIn("format", " ".join(command).casefold())

    def test_windows_discovery_uses_read_only_volume_queries(self):
        payload = [{
            "DiskDevice": "PhysicalDrive2",
            "Mountpoint": "E:\\\\",
            "Label": "Ventoy",
            "Filesystem": "exFAT",
            "SizeBytes": 123456,
        }]
        completed = Mock(stdout=json.dumps(payload))
        with patch("bootpro.core.ventoy.platform.system", return_value="Windows"), \
             patch("bootpro.core.ventoy.subprocess.run", return_value=completed) as run:
            found = list_ventoy_partitions()
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0].disk_device, "PhysicalDrive2")
        self.assertEqual(found[0].label, "Ventoy")
        command = " ".join(run.call_args.args[0]).casefold()
        self.assertIn("get-partition", command)
        self.assertNotIn("format-volume", command)
        self.assertNotIn("clear-disk", command)

    def test_copy_rejects_insufficient_space_before_creating_partial_file(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source = root / "large.iso"
            destination = root / "usb"
            destination.mkdir()
            source.write_bytes(b"iso data")
            with patch("bootpro.core.ventoy.shutil.disk_usage") as usage:
                usage.return_value.free = 1
                with self.assertRaises(OSError):
                    copy_iso_without_overwrite(source, destination)
            self.assertEqual(list(destination.iterdir()), [])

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
