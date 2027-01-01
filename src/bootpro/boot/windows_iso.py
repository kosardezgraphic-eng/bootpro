"""Read-only inspection of Windows installation ISO images.

This module does not mount, extract, modify, or boot an ISO. It parses the
ISO-9660 primary volume descriptor and directory records directly.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import hashlib

SECTOR_SIZE = 2048
PVD_SECTOR = 16
MAX_DIRECTORY_BYTES = 64 * 1024 * 1024


class IsoInspectionError(ValueError):
    """The image is not a readable ISO-9660 image supported by this parser."""


@dataclass(frozen=True)
class WindowsIsoReport:
    path: Path
    size_bytes: int
    sha256: str
    iso9660: bool
    boot_catalog: bool
    bios_boot_entry: bool
    efi_boot_entry: bool
    bootmgr: bool
    boot_bcd: bool
    boot_sdi: bool
    boot_wim: bool
    efi_bootx64: bool
    is_windows_installer: bool
    uefi_x64_ready: bool
    legacy_bios_ready: bool
    notes: tuple[str, ...]


def _u32le(data: bytes, offset: int) -> int:
    return int.from_bytes(data[offset:offset + 4], "little")


def _read_exact(handle, offset: int, length: int) -> bytes:
    handle.seek(offset)
    data = handle.read(length)
    if len(data) != length:
        raise IsoInspectionError("Unexpected end of ISO image")
    return data


def _parse_record(record: bytes) -> tuple[str, int, int, bool] | None:
    if not record or record[0] == 0:
        return None
    length = record[0]
    if length < 34 or length > len(record):
        raise IsoInspectionError("Invalid ISO directory record")
    name_len = record[32]
    if 33 + name_len > length:
        raise IsoInspectionError("Invalid ISO directory identifier")
    raw_name = record[33:33 + name_len]
    if raw_name == b"\x00":
        name = "."
    elif raw_name == b"\x01":
        name = ".."
    else:
        name = raw_name.decode("ascii", errors="replace")
        if ";" in name:
            name = name.rsplit(";", 1)[0]
        name = name.rstrip(".")
    extent = _u32le(record, 2)
    size = _u32le(record, 10)
    is_dir = bool(record[25] & 0x02)
    return name.casefold(), extent, size, is_dir


def _directory_entries(handle, extent: int, size: int):
    if size < 0 or size > MAX_DIRECTORY_BYTES:
        raise IsoInspectionError("ISO directory exceeds inspection safety limit")
    data = _read_exact(handle, extent * SECTOR_SIZE, size)
    offset = 0
    while offset < len(data):
        record_len = data[offset]
        if record_len == 0:
            offset = ((offset // SECTOR_SIZE) + 1) * SECTOR_SIZE
            continue
        record = data[offset:offset + record_len]
        parsed = _parse_record(record)
        if parsed is not None:
            yield parsed
        offset += record_len


def _find_path(handle, root_extent: int, root_size: int, path: str) -> bool:
    current_extent, current_size = root_extent, root_size
    parts = [part.casefold() for part in path.strip("/").split("/") if part]
    if not parts:
        return False
    is_dir = True
    for index, part in enumerate(parts):
        found = None
        for name, extent, size, child_is_dir in _directory_entries(
            handle, current_extent, current_size
        ):
            if name == part:
                found = (extent, size, child_is_dir)
                break
        if found is None:
            return False
        current_extent, current_size, is_dir = found
        if index < len(parts) - 1 and not is_dir:
            return False
    return True


def _el_torito_entries(handle) -> tuple[bool, bool, bool]:
    catalog_lba = None
    for sector in range(PVD_SECTOR, PVD_SECTOR + 64):
        descriptor = _read_exact(handle, sector * SECTOR_SIZE, SECTOR_SIZE)
        if descriptor[1:6] != b"CD001" or descriptor[6] != 1:
            break
        if descriptor[0] == 255:
            break
        if descriptor[0] == 0 and descriptor[7:30].startswith(
            b"EL TORITO SPECIFICATION"
        ):
            catalog_lba = _u32le(descriptor, 71)
            break
    if catalog_lba is None:
        return False, False, False
    catalog = _read_exact(handle, catalog_lba * SECTOR_SIZE, SECTOR_SIZE)
    validation = catalog[:32]
    checksum = sum(
        int.from_bytes(validation[i:i + 2], "little")
        for i in range(0, 32, 2)
    ) & 0xFFFF
    valid = (
        validation[0] == 1
        and validation[30:32] == b"\x55\xaa"
        and checksum == 0
    )
    if not valid:
        return True, False, False
    bios = catalog[32] == 0x88
    efi = False
    offset = 32
    while offset + 32 <= len(catalog):
        entry = catalog[offset:offset + 32]
        if entry[0] in (0x90, 0x91):
            platform = entry[1]
            count = int.from_bytes(entry[2:4], "little")
            efi = efi or platform == 0xEF
            offset += 32 * (1 + count)
            if entry[0] == 0x91:
                break
            continue
        if entry[0] == 0x88:
            bios = True
        if entry[0] == 0:
            break
        offset += 32
    return True, bios, efi


def inspect_windows_iso(
    path: str | Path, *, calculate_sha256: bool = True
) -> WindowsIsoReport:
    """Inspect an ISO read-only; never extracts or writes to the source image."""
    image = Path(path).expanduser()
    if not image.is_file():
        raise IsoInspectionError("ISO file does not exist")
    size = image.stat().st_size
    if size < (PVD_SECTOR + 1) * SECTOR_SIZE:
        raise IsoInspectionError("File is too small to be an ISO-9660 image")

    with image.open("rb") as handle:
        pvd = _read_exact(handle, PVD_SECTOR * SECTOR_SIZE, SECTOR_SIZE)
        if pvd[0] != 1 or pvd[1:6] != b"CD001" or pvd[6] != 1:
            raise IsoInspectionError("ISO-9660 primary volume descriptor not found")
        root_record_len = pvd[156]
        root_record = pvd[156:156 + root_record_len]
        root = _parse_record(root_record)
        if root is None or not root[3]:
            raise IsoInspectionError("ISO root directory record is invalid")
        root_extent, root_size = root[1], root[2]

        has_bootmgr = _find_path(handle, root_extent, root_size, "BOOTMGR")
        has_bcd = _find_path(handle, root_extent, root_size, "BOOT/BCD")
        has_sdi = _find_path(handle, root_extent, root_size, "BOOT/BOOT.SDI")
        has_wim = _find_path(handle, root_extent, root_size, "SOURCES/BOOT.WIM")
        has_efi = _find_path(handle, root_extent, root_size, "EFI/BOOT/BOOTX64.EFI")
        catalog, bios_entry, efi_entry = _el_torito_entries(handle)
        digest = ""
        if calculate_sha256:
            handle.seek(0)
            hasher = hashlib.sha256()
            for chunk in iter(lambda: handle.read(1024 * 1024), b""):
                hasher.update(chunk)
            digest = hasher.hexdigest()

    windows = has_bootmgr and has_bcd and has_sdi and has_wim
    notes: list[str] = []
    if not windows:
        notes.append(
            "Windows PE boot files were not fully recognized (BOOTMGR, BOOT/BCD, BOOT/BOOT.SDI, and SOURCES/BOOT.WIM are required)."
        )
    if windows and not (has_efi and efi_entry):
        notes.append("A complete x64 UEFI boot path was not detected.")
    if windows and not (catalog and bios_entry):
        notes.append("A BIOS El Torito boot entry was not detected.")
    notes.append("This is an ISO structure check only; it does not boot Windows Setup.")
    notes.append("BootPro currently has no production Windows ISO boot backend.")

    return WindowsIsoReport(
        path=image,
        size_bytes=size,
        sha256=digest,
        iso9660=True,
        boot_catalog=catalog,
        bios_boot_entry=bios_entry,
        efi_boot_entry=efi_entry,
        bootmgr=has_bootmgr,
        boot_bcd=has_bcd,
        boot_sdi=has_sdi,
        boot_wim=has_wim,
        efi_bootx64=has_efi,
        is_windows_installer=windows,
        uefi_x64_ready=windows and has_efi and efi_entry,
        legacy_bios_ready=windows and catalog and bios_entry,
        notes=tuple(notes),
    )
