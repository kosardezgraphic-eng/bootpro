import json
import unittest
from unittest.mock import Mock, patch

from bootpro.core.disks import list_removable_partitions


class RemovablePartitionTests(unittest.TestCase):
    def test_linux_lists_only_mounted_partitions_on_usb_disks(self):
        payload = {
            "blockdevices": [
                {
                    "path": "/dev/sdb", "type": "disk", "rm": 1,
                    "tran": "usb", "model": "USB Flash",
                    "children": [
                        {
                            "path": "/dev/sdb1", "type": "part", "size": 64 * 1024 * 1024,
                            "mountpoint": "/media/boot", "label": "BOOT", "fstype": "vfat",
                        },
                        {
                            "path": "/dev/sdb2", "type": "part", "size": 8 * 1024**3,
                            "mountpoint": "/media/data", "label": "DATA", "fstype": "ntfs",
                        },
                    ],
                },
                {
                    "path": "/dev/nvme0n1", "type": "disk", "rm": 0,
                    "tran": "nvme", "model": "Internal SSD",
                    "children": [{
                        "path": "/dev/nvme0n1p1", "type": "part", "size": 1000,
                        "mountpoint": "/", "label": "ROOT", "fstype": "ext4",
                    }],
                },
            ]
        }
        completed = Mock(stdout=json.dumps(payload))
        with patch("bootpro.core.disks.platform.system", return_value="Linux"), \
             patch("bootpro.core.disks.shutil.which", return_value="/usr/bin/lsblk"), \
             patch("bootpro.core.disks.subprocess.run", return_value=completed) as run:
            found = list_removable_partitions()

        self.assertEqual(len(found), 2)
        self.assertEqual(found[0].disk_device, "/dev/sdb")
        self.assertEqual(found[0].device, "/dev/sdb1")
        self.assertEqual(found[0].filesystem, "vfat")
        self.assertEqual(str(found[0].mountpoint), "/media/boot")
        self.assertEqual(found[1].filesystem, "ntfs")
        command = run.call_args.args[0]
        self.assertEqual(command[0], "lsblk")
        self.assertNotIn("mount", " ".join(command).casefold())
        self.assertNotIn("format", " ".join(command).casefold())

    def test_windows_uses_usb_bus_type_and_volume_queries(self):
        payload = [{
            "DiskDevice": "PhysicalDrive2",
            "DiskName": "USB Flash",
            "Device": "E:",
            "Mountpoint": "E:\\",
            "Label": "BOOT",
            "Filesystem": "FAT32",
            "SizeBytes": 64 * 1024 * 1024,
        }]
        completed = Mock(stdout=json.dumps(payload))
        with patch("bootpro.core.disks.platform.system", return_value="Windows"), \
             patch("bootpro.core.disks.subprocess.run", return_value=completed) as run:
            found = list_removable_partitions()

        self.assertEqual(len(found), 1)
        self.assertEqual(found[0].disk_device, "PhysicalDrive2")
        self.assertEqual(found[0].filesystem, "FAT32")
        self.assertEqual(str(found[0].mountpoint), "E:\\")
        command = " ".join(run.call_args.args[0]).casefold()
        self.assertIn("get-partition", command)
        self.assertIn("get-disk", command)
        self.assertNotIn("format-volume", command)
        self.assertNotIn("clear-disk", command)


if __name__ == "__main__":
    unittest.main()
