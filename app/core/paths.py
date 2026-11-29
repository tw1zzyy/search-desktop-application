import os
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class AppPaths:
    root: Path
    database_dir: Path
    backups_dir: Path
    logs_dir: Path

    @property
    def database_file(self) -> Path:
        return self.database_dir / "truckparts.db"


def get_app_paths() -> AppPaths:
    local_app_data = os.environ.get("LOCALAPPDATA")

    if not local_app_data:
        raise RuntimeError("LOCALAPPDATA environment variable is not set.")

    root = Path(local_app_data) / "TruckPartsManager"

    return AppPaths(
        root=root,
        database_dir=root / "database",
        backups_dir=root / "backups",
        logs_dir=root / "logs",
    )


def ensure_app_directories() -> AppPaths:
    paths = get_app_paths()

    directories = [
        paths.database_dir,
        paths.backups_dir,
        paths.logs_dir,
    ]

    for directory in directories:
        directory.mkdir(parents=True, exist_ok=True)

    return paths