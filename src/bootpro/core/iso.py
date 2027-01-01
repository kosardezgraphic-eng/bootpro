from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class IsoEntry:
    path: Path
    relative_path: str
    size_bytes: int


def scan_iso_files(root: str | Path) -> list[IsoEntry]:
    """Find ISO files recursively, with stable case-insensitive ordering."""
    base = Path(root).expanduser()
    if not base.exists() or not base.is_dir():
        return []
    entries: list[IsoEntry] = []
    for path in base.rglob("*"):
        if path.is_file() and path.suffix.casefold() == ".iso":
            try:
                entries.append(IsoEntry(path, path.relative_to(base).as_posix(), path.stat().st_size))
            except OSError:
                continue
    return sorted(entries, key=lambda item: item.relative_path.casefold())
