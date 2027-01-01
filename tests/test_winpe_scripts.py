from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]


class WinPEScriptSafetyTests(unittest.TestCase):
    def test_patcher_preserves_source_and_refuses_overwrite(self):
        script = (ROOT / "scripts" / "patch-winpe.ps1").read_text(encoding="utf-8")
        self.assertIn("Copy-Item -LiteralPath $source -Destination $output", script)
        self.assertIn("if ($source -eq $output)", script)
        self.assertIn("if (Test-Path -LiteralPath $output)", script)
        self.assertIn("WinPE-StorageWMI", script)
        self.assertIn("BOOTPRO_STARTUP_V1", script)

    def test_patcher_preserves_startnet_encoding_and_avoids_duplicate_wpeinit(self):
        script = (ROOT / "scripts" / "patch-winpe.ps1").read_text(encoding="utf-8")
        self.assertIn("[Text.Encoding]::Unicode", script)
        self.assertIn("[Text.Encoding]::BigEndianUnicode", script)
        self.assertIn("[Text.UTF8Encoding]::new($false)", script)
        self.assertIn("[IO.FileMode]::Append", script)
        self.assertIn("$content -notmatch '(?im)^\\s*wpeinit", script)
        self.assertNotIn("[IO.File]::AppendAllText", script)

    def test_winpe_launcher_mounts_iso_read_only(self):
        script = (ROOT / "scripts" / "winpe-startup.ps1").read_text(encoding="utf-8")
        self.assertIn("FileSystemLabel -eq 'BOOTDATA'", script)
        self.assertIn("Join-Path $Root 'ISO'", script)
        self.assertIn("Mount-DiskImage -ImagePath $iso -Access ReadOnly", script)
        self.assertIn("Start-Process -FilePath $setup -Wait", script)
        self.assertIn("Dismount-DiskImage", script)

    def test_winpe_scripts_do_not_contain_disk_mutation_commands(self):
        scripts = [
            ROOT / "scripts" / "patch-winpe.ps1",
            ROOT / "scripts" / "winpe-startup.ps1",
        ]
        forbidden = (
            "diskpart", "clear-disk", "initialize-disk", "format-volume",
            "new-partition", "set-partition", "convertto-gpt", "convertto-mbr",
        )
        for path in scripts:
            lowered = path.read_text(encoding="utf-8").casefold()
            self.assertFalse(any(token in lowered for token in forbidden), path.name)


if __name__ == "__main__":
    unittest.main()
