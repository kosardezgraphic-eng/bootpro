"""Non-destructive updater for BootPro files on an existing FAT32 USB partition.

This module copies only explicitly allow-listed BootPro boot files. It never
formats, partitions, mounts, erases, or deletes files. The original ISO files
on the separate NTFS data partition are not accessed.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path, PurePosixPath
import hashlib
import os
import shutil

from .disks import BootPartition, list_removable_partitions


class UsbUpdateError(ValueError):
    """The selected USB partition or update package is unsafe or incomplete."""


@dataclass(frozen=True)
class UpdatedBootFile:
    relative_path: str
    size_bytes: int
    sha256: str


@dataclass(frozen=True)
class UsbUpdateResult:
    usb_device: str
    usb_model: str
    partition_mountpoint: Path
    files: tuple[UpdatedBootFile, ...]


# Only these reserved BootPro paths may be replaced by this updater.
_ALLOWED_FILES = (
    "EFI/BOOT/BOOTX64.EFI",
    "BootPro/Tools/ipxe.efi",
    "BootPro/Tools/wimboot",
)


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _reject_symlink_components(root: Path, relative: PurePosixPath) -> Path:
    current = root
    for part in relative.parts:
        current = current / part
        if current.is_symlink():
            raise UsbUpdateError(f"Refusing a symbolic link in USB path: {current}")
    if not current.resolve(strict=False).is_relative_to(root.resolve(strict=True)):
        raise UsbUpdateError("Update destination escapes the selected USB partition")
    return current


def update_usb_boot_components(
    partition: BootPartition,
    artifact_root: str | Path,
) -> UsbUpdateResult:
    """Atomically update the three reserved UEFI boot files on mounted FAT32.

    The caller must pass a BootPartition returned by the read-only USB
    inventory. This is an updater, not a formatter or initial USB installer.
    It intentionally preserves all other files and directories.
    """
    if partition.filesystem.casefold() not in {"vfat", "fat", "fat32"}:
        raise UsbUpdateError("Only a FAT32 USB boot partition can be updated")
    if not partition.device or not partition.disk_device or not partition.disk_name:
        raise UsbUpdateError("USB identity information is incomplete")
    root = Path(partition.mountpoint).resolve(strict=True)
    if not root.is_dir():
        raise UsbUpdateError("The selected USB partition is not mounted")

    # Re-enumerate immediately before any write so a stale mountpoint or
    # swapped device cannot silently redirect the update to another volume.
    current_partitions = list_removable_partitions()
    still_selected = any(
        current.disk_device == partition.disk_device
        and current.device == partition.device
        and Path(current.mountpoint).resolve(strict=True) == root
        and current.filesystem.casefold() in {"vfat", "fat", "fat32"}
        and current.size_bytes == partition.size_bytes
        for current in current_partitions
    )
    if not still_selected:
        raise UsbUpdateError(
            "The selected USB partition is no longer present with the same identity; refresh the USB list"
        )
    source_root = Path(artifact_root).expanduser().resolve(strict=True)
    if not source_root.is_dir():
        raise UsbUpdateError("The selected update package is not a directory")

    prepared: list[tuple[str, Path, Path, int, str]] = []
    for relative_text in _ALLOWED_FILES:
        relative = PurePosixPath(relative_text)
        source = source_root.joinpath(*relative.parts)
        if source.is_symlink() or not source.is_file():
            raise UsbUpdateError(f"Required update file is missing or unsafe: {relative_text}")
        size = source.stat().st_size
        if size <= 0 or size > 0xFFFFFFFF:
            raise UsbUpdateError(f"Update file has an invalid FAT32 size: {relative_text}")
        destination = _reject_symlink_components(root, relative)
        prepared.append((relative_text, source, destination, size, _sha256(source)))

    # Verify all sources before writing anything. Destination writes are
    # per-file atomic; files not on the allow-list are never touched.
    updated: list[UpdatedBootFile] = []
    for relative_text, source, destination, size, expected_hash in prepared:
        destination.parent.mkdir(parents=True, exist_ok=True)
        if destination.is_symlink():
            raise UsbUpdateError(f"Refusing to replace symbolic link: {destination}")
        temporary = destination.with_name(destination.name + ".bootpro-update")
        if temporary.exists() or temporary.is_symlink():
            raise UsbUpdateError(f"Update temporary file already exists: {temporary}")
        try:
            with source.open("rb") as input_stream, temporary.open("xb") as output:
                shutil.copyfileobj(input_stream, output, length=1024 * 1024)
                output.flush()
                os.fsync(output.fileno())
            if temporary.stat().st_size != size or _sha256(temporary) != expected_hash:
                raise UsbUpdateError(f"Copied file verification failed: {relative_text}")
            os.replace(temporary, destination)
        except Exception:
            temporary.unlink(missing_ok=True)
            raise
        updated.append(UpdatedBootFile(relative_text, size, expected_hash))

    return UsbUpdateResult(
        usb_device=partition.device,
        usb_model=partition.disk_name,
        partition_mountpoint=root,
        files=tuple(updated),
    )
