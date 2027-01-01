"""Safe extraction of the minimal Windows PE boot payload from an ISO.

The source ISO is opened read-only and is never modified. The destination must
be an already-mounted boot partition selected by the caller. This module does
not format, partition, mount, or otherwise identify a physical disk.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import hashlib
import os

from .windows_iso import (
    SECTOR_SIZE,
    IsoInspectionError,
    _directory_entries,
)


class WindowsBootStageError(ValueError):
    """The ISO or destination cannot safely stage a Windows boot payload."""


@dataclass(frozen=True)
class StagedBootFile:
    source_path: str
    destination: Path
    size_bytes: int
    sha256: str


@dataclass(frozen=True)
class WindowsBootStageResult:
    iso_sha256: str
    destination_root: Path
    files: tuple[StagedBootFile, ...]


# wimboot expects these flat virtual filenames. Keep the original ISO paths
# in the report so the operator can audit exactly where each file came from.
_REQUIRED_FILES = (
    ("bootmgr", "bootmgr"),
    ("boot/bcd", "BCD"),
    ("boot/boot.sdi", "boot.sdi"),
    ("sources/boot.wim", "boot.wim"),
)
_MAX_FAT32_FILE_SIZE = 0xFFFFFFFF


def _find_iso_file(handle, root_extent: int, root_size: int, iso_path: str):
    extent, size = root_extent, root_size
    parts = [part.casefold() for part in iso_path.strip("/").split("/") if part]
    if not parts:
        raise WindowsBootStageError("Empty ISO path")
    for index, part in enumerate(parts):
        found = None
        for name, child_extent, child_size, is_dir in _directory_entries(
            handle, extent, size
        ):
            if name == part:
                found = (child_extent, child_size, is_dir)
                break
        if found is None:
            raise WindowsBootStageError(f"Required Windows boot file is missing: {iso_path}")
        extent, size, is_dir = found
        if index < len(parts) - 1 and not is_dir:
            raise WindowsBootStageError(f"Invalid ISO directory in path: {iso_path}")
    if is_dir:
        raise WindowsBootStageError(f"Expected a file, found a directory: {iso_path}")
    if size > _MAX_FAT32_FILE_SIZE:
        raise WindowsBootStageError(
            f"{iso_path} exceeds the FAT32 4 GiB minus 1 byte file-size limit"
        )
    return extent, size


def _hash_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def stage_windows_boot_payload(
    iso_path: str | Path, boot_partition_root: str | Path
) -> WindowsBootStageResult:
    """Extract four wimboot inputs to a unique folder on an existing boot volume.

    No disk discovery or disk-writing commands are used. Existing files are
    never overwritten. The caller is responsible for ensuring the supplied
    destination is the intended, already-mounted FAT32 boot partition.
    """
    source = Path(iso_path).expanduser().resolve(strict=True)
    root = Path(boot_partition_root).expanduser().resolve(strict=True)
    if not source.is_file() or source.suffix.casefold() != ".iso":
        raise WindowsBootStageError("Source must be an existing ISO file")
    if not root.is_dir():
        raise WindowsBootStageError("Destination must be an existing mounted directory")

    # Hash the entire source first. The digest gives each ISO a stable,
    # collision-resistant destination folder without changing the ISO.
    iso_digest = _hash_file(source)
    bootpro_dir = root / "BootPro"
    images_dir = bootpro_dir / "Images"
    # Do not follow pre-existing symlinks/junctions outside the selected volume.
    if bootpro_dir.is_symlink() or images_dir.is_symlink():
        raise WindowsBootStageError("Destination path contains a symbolic link")
    target = images_dir / iso_digest[:16]
    if target.exists():
        raise WindowsBootStageError(
            "A payload folder for this ISO already exists; refusing to overwrite it"
        )

    source_stat_before = source.stat()
    with source.open("rb") as image:
        image.seek(16 * SECTOR_SIZE)
        pvd = image.read(SECTOR_SIZE)
        if len(pvd) != SECTOR_SIZE or pvd[0] != 1 or pvd[1:6] != b"CD001" or pvd[6] != 1:
            raise IsoInspectionError("ISO-9660 primary volume descriptor not found")
        root_len = pvd[156]
        root_record = pvd[156:156 + root_len]
        if len(root_record) < 34 or root_record[0] < 34 or not (root_record[25] & 0x02):
            raise IsoInspectionError("ISO root directory record is invalid")
        root_extent = int.from_bytes(root_record[2:6], "little")
        root_size = int.from_bytes(root_record[10:14], "little")

        entries = []
        total_bytes = 0
        for iso_name, output_name in _REQUIRED_FILES:
            extent, size = _find_iso_file(image, root_extent, root_size, iso_name)
            entries.append((iso_name, output_name, extent, size))
            total_bytes += size

        if total_bytes > _free_bytes(root):
            raise OSError("Not enough free space on the selected boot partition")

        # Create the directory only after all required paths and free space
        # have been validated. Files are written atomically and never replaced.
        target.mkdir(parents=True, exist_ok=False)
        staged: list[StagedBootFile] = []
        try:
            for iso_name, output_name, extent, size in entries:
                destination = target / output_name
                temporary = target / (output_name + ".bootpro-partial")
                digest = hashlib.sha256()
                remaining = size
                image.seek(extent * SECTOR_SIZE)
                with temporary.open("xb") as output:
                    while remaining:
                        chunk = image.read(min(1024 * 1024, remaining))
                        if not chunk:
                            raise IsoInspectionError(
                                f"Unexpected end of ISO while extracting {iso_name}"
                            )
                        output.write(chunk)
                        digest.update(chunk)
                        remaining -= len(chunk)
                    output.flush()
                    os.fsync(output.fileno())
                temporary.rename(destination)
                staged.append(StagedBootFile(
                    source_path=iso_name,
                    destination=destination,
                    size_bytes=size,
                    sha256=digest.hexdigest(),
                ))
        except Exception:
            # Remove only files created inside this newly-created content folder.
            for child in target.iterdir():
                if child.is_file():
                    child.unlink(missing_ok=True)
            target.rmdir()
            raise

    source_stat_after = source.stat()
    if (
        source_stat_before.st_size != source_stat_after.st_size
        or source_stat_before.st_mtime_ns != source_stat_after.st_mtime_ns
    ):
        for child in target.iterdir():
            if child.is_file():
                child.unlink(missing_ok=True)
        target.rmdir()
        raise WindowsBootStageError("Source ISO changed while staging was in progress")

    return WindowsBootStageResult(
        iso_sha256=iso_digest,
        destination_root=target,
        files=tuple(staged),
    )


def _free_bytes(path: Path) -> int:
    import shutil
    return shutil.disk_usage(path).free
