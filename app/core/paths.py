import json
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
        return get_database_file()


def get_app_root() -> Path:
    local_app_data = os.environ.get("LOCALAPPDATA")
    if not local_app_data:
        raise RuntimeError("LOCALAPPDATA environment variable is not set.")
    return Path(local_app_data) / "TruckPartsManager"


def settings_file() -> Path:
    return get_app_root() / "settings.json"


def get_legacy_database_file() -> Path:
    return get_app_root() / "database" / "truckparts.db"


def get_database_file() -> Path:
    config = settings_file()
    if config.exists():
        try:
            data = json.loads(config.read_text(encoding="utf-8"))
            value = data.get("database_path")
            if value:
                return Path(value).expanduser().resolve()
        except (OSError, ValueError, TypeError):
            pass
    return get_legacy_database_file()


def save_database_file(path: str | Path) -> None:
    root = get_app_root()
    root.mkdir(parents=True, exist_ok=True)
    settings_file().write_text(
        json.dumps({"database_path": str(Path(path).expanduser().resolve())}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def get_app_paths() -> AppPaths:
    root = get_app_root()
    database_file = get_database_file()
    return AppPaths(
        root=root,
        database_dir=database_file.parent,
        backups_dir=root / "backups",
        logs_dir=root / "logs",
    )


def ensure_app_directories() -> AppPaths:
    paths = get_app_paths()
    for directory in (paths.database_dir, paths.backups_dir, paths.logs_dir):
        directory.mkdir(parents=True, exist_ok=True)
    return paths
