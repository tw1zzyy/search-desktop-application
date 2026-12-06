import sqlite3
from pathlib import Path

from PySide6.QtWidgets import QFileDialog, QMessageBox

from app.core.paths import get_legacy_database_file, get_database_file, save_database_file, settings_file


def choose_database_on_first_start(parent=None) -> bool:
    """Ask for a database file before importing the SQLAlchemy engine."""
    current = get_database_file()
    # Ask once on every installation. For an existing installation, the current
    # database path is preselected so the user can keep it or choose another one.
    if settings_file().exists() and current.exists():
        return True

    current.parent.mkdir(parents=True, exist_ok=True)
    suggested = current if current.exists() else Path.home() / "Documents" / "TruckPartsManager" / "truckparts.db"
    selected, _ = QFileDialog.getSaveFileName(
        parent,
        "Выберите файл базы данных",
        str(suggested),
        "База данных SQLite (*.db)",
    )
    if not selected:
        QMessageBox.information(parent, "База данных не выбрана", "Для запуска приложения необходимо выбрать файл базы данных.")
        return False

    target = Path(selected).expanduser().resolve()
    if target.suffix.lower() != ".db":
        target = target.with_suffix(".db")
    target.parent.mkdir(parents=True, exist_ok=True)

    legacy = get_legacy_database_file()
    if not target.exists() and legacy.exists() and legacy.resolve() != target:
        try:
            with sqlite3.connect(legacy) as source, sqlite3.connect(target) as destination:
                source.backup(destination)
        except sqlite3.Error as error:
            QMessageBox.critical(parent, "Ошибка переноса", f"Не удалось скопировать существующую базу данных:\n{error}")
            return False
    save_database_file(target)
    return True
