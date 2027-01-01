"""Read-only inspection of Windows installation ISO images.

PyCdlib is used to inspect ISO-9660, Joliet, and UDF namespaces. The source
image is opened read-only and is never modified.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import hashlib

import pycdlib

SECTOR_SIZE = 2048
PVD_SECTOR = 16
_REQUIRED_PATHS = (
    "bootmgr",
    "boot/bcd",
    "boot/boot.sdi",
    "sources/boot.wim",
)


class IsoInspectionError(ValueError):
    """The image is not a readable ISO image supported by the parser."""


@dataclass(frozen=True)
class WindowsIsoReport:
    path: Path
    size_bytes: int
    sha256: str
    iso9660: bool
    udf: bool
    joliet: bool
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


def _normalise_iso_path(value: str) -> str:
    parts = []
    for part in value.replace("\\", "/").strip("/").split("/"):
        if not part:
            continue
        if ";" in part:
            part = part.rsplit(";", 1)[0]
        parts.append(part.rstrip(".").casefold())
    return "/".join(parts)


def _namespace_order(iso: pycdlib.PyCdlib) -> list[str]:
    namespaces: list[str] = []
    if iso.has_udf():
        namespaces.append("udf_path")
    if iso.has_joliet():
        namespaces.append("joliet_path")
    namespaces.append("iso_path")
    return namespaces


def _namespace_index(iso: pycdlib.PyCdlib, namespace: str) -> dict[str, str]:
    """Build a case-insensitive path index while preserving source path spelling."""
    index: dict[str, str] = {}
    try:
        for directory, directories, files in iso.walk(**{namespace: "/"}):
            parent = directory.rstrip("/")
            for name in (*directories, *files):
                if name in (".", ".."):
                    continue
                full_path = f"{parent}/{name}" if parent else f"/{name}"
                index.setdefault(_normalise_iso_path(full_path), full_path)
    except Exception as exc:
        raise IsoInspectionError(
            f"Unable to enumerate the ISO {namespace.removesuffix('_path')} namespace: {exc}"
        ) from exc
    return index


def resolve_windows_boot_files(
    iso: pycdlib.PyCdlib, *, require_all: bool = True
) -> tuple[str, dict[str, str], dict[str, int]]:
    """Select the best namespace and resolve Windows boot files.

    Inspection may request partial results for non-Windows ISO images. Staging
    requires all four files and therefore uses the default strict mode.
    """
    best: tuple[str, dict[str, str], dict[str, int]] | None = None
    last_error: Exception | None = None
    for namespace in _namespace_order(iso):
        try:
            index = _namespace_index(iso, namespace)
            paths = {
                wanted: index.get(_normalise_iso_path(wanted))
                for wanted in _REQUIRED_PATHS
            }
            resolved = {key: value for key, value in paths.items() if value}
            sizes: dict[str, int] = {}
            for wanted, actual_path in resolved.items():
                extents = iso.get_file_byte_extents(**{namespace: actual_path})
                sizes[wanted] = sum(length for _offset, length in extents)
            candidate = (namespace, resolved, sizes)
            if best is None or len(resolved) > len(best[1]):
                best = candidate
            if len(resolved) == len(_REQUIRED_PATHS):
                return candidate
        except Exception as exc:
            last_error = exc
    if best is not None and not require_all:
        return best
    if last_error is not None:
        raise IsoInspectionError(f"Unable to inspect Windows boot files: {last_error}") from last_error
    raise IsoInspectionError(
        "Windows PE boot files were not found in the ISO-9660, Joliet, or UDF namespace"
    )


def _el_torito_entries(path: Path) -> tuple[bool, bool, bool]:
    """Read the ISO-9660 boot catalog when a primary volume descriptor exists."""
    catalog_lba = None
    try:
        with path.open("rb") as handle:
            for sector in range(PVD_SECTOR, PVD_SECTOR + 64):
                handle.seek(sector * SECTOR_SIZE)
                descriptor = handle.read(SECTOR_SIZE)
                if len(descriptor) != SECTOR_SIZE:
                    break
                if descriptor[1:6] != b"CD001" or descriptor[6] != 1:
                    break
                if descriptor[0] == 255:
                    break
                if descriptor[0] == 0 and descriptor[7:30].startswith(
                    b"EL TORITO SPECIFICATION"
                ):
                    catalog_lba = int.from_bytes(descriptor[71:75], "little")
                    break
            if catalog_lba is None:
                return False, False, False
            handle.seek(catalog_lba * SECTOR_SIZE)
            catalog = handle.read(SECTOR_SIZE)
    except OSError:
        return False, False, False

    if len(catalog) != SECTOR_SIZE:
        return True, False, False
    validation = catalog[:32]
    checksum = sum(
        int.from_bytes(validation[i:i + 2], "little")
        for i in range(0, 32, 2)
    ) & 0xFFFF
    valid = (
        validation[0] == 1
        and validation[30:32] == b"\\x55\\xaa"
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
    if size < 32 * SECTOR_SIZE:
        raise IsoInspectionError("File is too small to be a readable ISO image")

    iso = pycdlib.PyCdlib()
    try:
        try:
            iso.open(str(image), mode="rb")
        except Exception as exc:
            raise IsoInspectionError(f"Unable to open ISO image: {exc}") from exc

        udf = iso.has_udf()
        joliet = iso.has_joliet()
        namespace, resolved, _sizes = resolve_windows_boot_files(iso, require_all=False)
        has_bootmgr = "bootmgr" in resolved
        has_bcd = "boot/bcd" in resolved
        has_sdi = "boot/boot.sdi" in resolved
        has_wim = "sources/boot.wim" in resolved

        index = _namespace_index(iso, namespace)
        has_efi = _normalise_iso_path("efi/boot/bootx64.efi") in index
        catalog, bios_entry, efi_entry = _el_torito_entries(image)
        digest = ""
        if calculate_sha256:
            hasher = hashlib.sha256()
            with image.open("rb") as handle:
                for chunk in iter(lambda: handle.read(1024 * 1024), b""):
                    hasher.update(chunk)
            digest = hasher.hexdigest()
    finally:
        iso.close()

    with image.open("rb") as handle:
        handle.seek(PVD_SECTOR * SECTOR_SIZE)
        pvd = handle.read(SECTOR_SIZE)
    has_iso9660 = (
        len(pvd) == SECTOR_SIZE
        and pvd[0] == 1
        and pvd[1:6] == b"CD001"
        and pvd[6] == 1
    )

    windows = has_bootmgr and has_bcd and has_sdi and has_wim
    notes: list[str] = []
    if udf:
        notes.append("UDF filesystem detected and inspected.")
    if namespace == "udf_path":
        notes.append("Windows boot files were resolved from the UDF namespace.")
    if not windows:
        notes.append(
            "Windows PE boot files were not fully recognized (BOOTMGR, BOOT/BCD, BOOT/BOOT.SDI, and SOURCES/BOOT.WIM are required)."
        )
    if windows and not (has_efi and efi_entry):
        notes.append("A complete x64 UEFI boot path was not detected.")
    if windows and not (catalog and bios_entry):
        notes.append("A BIOS El Torito boot entry was not detected.")
    notes.append("This is an ISO structure check only; it does not boot Windows Setup.")

    return WindowsIsoReport(
        path=image,
        size_bytes=size,
        sha256=digest,
        iso9660=has_iso9660,
        udf=udf,
        joliet=joliet,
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
