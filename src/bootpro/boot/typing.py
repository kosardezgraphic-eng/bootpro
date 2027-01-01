from dataclasses import dataclass


@dataclass(frozen=True)
class GrubMenuItem:
    title: str
    relative_path: str
