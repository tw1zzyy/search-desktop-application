import sqlite3
from datetime import datetime
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QApplication, QAbstractItemView, QFileDialog, QHBoxLayout, QLabel,
    QMessageBox, QPushButton, QLineEdit, QTableWidget, QTableWidgetItem,
    QVBoxLayout, QWidget,
)

from app.core.database import SessionLocal, engine
from app.core.paths import get_app_paths, get_database_file, save_database_file
from app.services.part_service import PartService


class DatabasePage(QWidget):
    """Browse active and archived records and manage the database file."""

    def __init__(self):
        super().__init__()
        self._setup_ui()
        self.load_parts()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(32, 28, 32, 28)
        layout.setSpacing(16)

        title = QLabel("База данных")
        title.setObjectName("PageTitle")
        layout.addWidget(title)

        path_row = QHBoxLayout()
        self.path_label = QLabel()
        self.path_label.setObjectName("MutedText")
        self.path_label.setWordWrap(True)
        path_row.addWidget(self.path_label, 1)
        change_path = QPushButton("Изменить расположение")
        change_path.setObjectName("SecondaryButton")
        change_path.clicked.connect(self.change_database_location)
        path_row.addWidget(change_path)
        layout.addLayout(path_row)

        toolbar = QHBoxLayout()
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Поиск по названию или артикулу...")
        self.search_input.setClearButtonEnabled(True)
        self.search_input.textChanged.connect(self.load_parts)
        toolbar.addWidget(self.search_input, 1)

        archive_button = QPushButton("Удалить из активных")
        archive_button.setObjectName("DangerButton")
        archive_button.clicked.connect(self.archive_selected)
        toolbar.addWidget(archive_button)
        restore_button = QPushButton("Восстановить")
        restore_button.setObjectName("PrimaryButton")
        restore_button.clicked.connect(self.restore_selected)
        toolbar.addWidget(restore_button)

        delete_button = QPushButton("Удалить навсегда")
        delete_button.setObjectName("DangerButton")
        delete_button.clicked.connect(self.permanently_delete_selected)
        toolbar.addWidget(delete_button)

        clear_archive_button = QPushButton("Очистить архив полностью")
        clear_archive_button.setObjectName("DangerButton")
        clear_archive_button.clicked.connect(self.clear_archive)
        toolbar.addWidget(clear_archive_button)
        layout.addLayout(toolbar)

        self.table = QTableWidget(0, 5)
        self.table.setHorizontalHeaderLabels(["Название", "Артикул", "Описание", "Количество", "Статус"])
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setAlternatingRowColors(True)
        self.table.setShowGrid(False)
        self.table.verticalHeader().setVisible(False)
        self.table.verticalHeader().setDefaultSectionSize(40)
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.setColumnWidth(0, 210)
        self.table.setColumnWidth(1, 130)
        self.table.setColumnWidth(2, 300)
        self.table.setColumnWidth(3, 95)
        layout.addWidget(self.table, 1)
        self.status_label = QLabel()
        self.status_label.setObjectName("MutedText")
        layout.addWidget(self.status_label)

    def load_parts(self):
        try:
            with SessionLocal() as session:
                service = PartService(session)
                query = self.search_input.text().strip()
                parts = service.search(query, include_inactive=True) if query else service.get_all(include_inactive=True)
                rows = [(p.id, p.name, p.article_number or "—", p.description or "—",
                         p.inventory.quantity if p.inventory else 0,
                         "Активна" if p.is_active else "Удалена") for p in parts]
            self.table.setRowCount(len(rows))
            for row, values in enumerate(rows):
                part_id, *cells = values
                for column, value in enumerate(cells):
                    item = QTableWidgetItem(str(value))
                    if column == 0:
                        item.setData(Qt.ItemDataRole.UserRole, part_id)
                    if column in (3,):
                        item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                    self.table.setItem(row, column, item)
            self.status_label.setText(f"Записей в базе: {len(rows)}")
            self.path_label.setText(f"Файл базы данных: {get_database_file()}")
        except Exception as error:
            QMessageBox.critical(self, "Ошибка базы данных", f"Не удалось загрузить записи:\n{error}")

    def _selected(self):
        row = self.table.currentRow()
        item = self.table.item(row, 0) if row >= 0 else None
        if item is None:
            QMessageBox.information(self, "Выбор запчасти", "Сначала выберите запись в таблице.")
            return None
        return item.data(Qt.ItemDataRole.UserRole)

    def archive_selected(self):
        part_id = self._selected()
        if part_id is None:
            return
        answer = QMessageBox.question(
            self, "Удалить запчасть",
            "Запчасть исчезнет из активного каталога. История операций сохранится. При восстановлении остаток будет сброшен до 0. Продолжить?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if answer != QMessageBox.StandardButton.Yes:
            return
        try:
            with SessionLocal() as session:
                PartService(session).deactivate(part_id)
            self.load_parts()
        except ValueError as error:
            QMessageBox.warning(self, "Ошибка", str(error))

    def restore_selected(self):
        part_id = self._selected()
        if part_id is None:
            return
        try:
            with SessionLocal() as session:
                PartService(session).restore(part_id)
            self.load_parts()
        except ValueError as error:
            QMessageBox.warning(self, "Ошибка восстановления", str(error))

    def _create_safety_backup(self):
        """Create a SQLite-consistent backup before irreversible deletion."""
        database_file = get_database_file().resolve()
        if not database_file.exists():
            raise OSError("Файл базы данных не найден.")
        backup_dir = get_app_paths().backups_dir
        backup_dir.mkdir(parents=True, exist_ok=True)
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        backup_file = backup_dir / f"truckparts_before_permanent_delete_{stamp}.db"
        with sqlite3.connect(database_file) as source, sqlite3.connect(backup_file) as destination:
            source.backup(destination)
        return backup_file

    def permanently_delete_selected(self):
        part_id = self._selected()
        if part_id is None:
            return
        row = self.table.currentRow()
        status = self.table.item(row, 4).text() if row >= 0 and self.table.item(row, 4) else ""
        if status != "Удалена":
            QMessageBox.warning(self, "Нельзя удалить", "Навсегда можно удалить только запчасть из архива.")
            return
        answer = QMessageBox.question(
            self, "Удалить навсегда",
            "Запись, складской остаток и вся история операций этой запчасти будут безвозвратно удалены.\n\nПродолжить?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if answer != QMessageBox.StandardButton.Yes:
            return
        try:
            backup = self._create_safety_backup()
            with SessionLocal() as session:
                PartService(session).permanently_delete(part_id)
            self.load_parts()
            QMessageBox.information(self, "Удалено", f"Запчасть удалена навсегда.\nРезервная копия: {backup}")
        except (OSError, ValueError, sqlite3.Error) as error:
            QMessageBox.critical(self, "Ошибка удаления", str(error))

    def clear_archive(self):
        with SessionLocal() as session:
            archived_count = sum(1 for part in PartService(session).get_all(include_inactive=True) if not part.is_active)
        if archived_count == 0:
            QMessageBox.information(self, "Архив пуст", "В архиве нет запчастей для удаления.")
            return
        answer = QMessageBox.question(
            self, "Очистить архив полностью",
            f"Будут безвозвратно удалены {archived_count} архивных запчастей, их складские записи и вся история операций.\n\nАктивные запчасти останутся без изменений.\n\nПродолжить?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if answer != QMessageBox.StandardButton.Yes:
            return
        try:
            backup = self._create_safety_backup()
            with SessionLocal() as session:
                deleted_count = PartService(session).permanently_delete_all_archived()
            self.load_parts()
            QMessageBox.information(
                self, "Архив очищен",
                f"Удалено запчастей: {deleted_count}.\nАктивные записи сохранены.\nРезервная копия: {backup}",
            )
        except (OSError, ValueError, sqlite3.Error) as error:
            QMessageBox.critical(self, "Ошибка очистки архива", str(error))

    def change_database_location(self):
        current = get_database_file().resolve()
        selected, _ = QFileDialog.getSaveFileName(
            self, "Выберите новое расположение базы данных", str(current), "SQLite (*.db)"
        )
        if not selected:
            return
        target = Path(selected).expanduser().resolve()
        if target.suffix.lower() != ".db":
            target = target.with_suffix(".db")
        if target == current:
            return
        if target.exists():
            QMessageBox.warning(self, "Файл уже существует", "Выберите новый файл. Существующая база не будет перезаписана.")
            return
        answer = QMessageBox.question(
            self, "Перенос базы данных",
            f"Будет создана полная копия текущей базы данных в:\n{target}\n\nПосле переноса потребуется перезапустить приложение. Продолжить?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if answer != QMessageBox.StandardButton.Yes:
            return
        try:
            target.parent.mkdir(parents=True, exist_ok=True)
            with engine.connect() as connection:
                connection.exec_driver_sql("PRAGMA wal_checkpoint(FULL)")
            with sqlite3.connect(current) as source, sqlite3.connect(target) as destination:
                source.backup(destination)
            save_database_file(target)
            QMessageBox.information(
                self, "База данных перенесена",
                "Копия базы данных создана успешно. Приложение будет закрыто. Запустите его снова, чтобы использовать новое расположение.",
            )
            QApplication.instance().quit()
        except (OSError, sqlite3.Error) as error:
            if target.exists():
                try:
                    target.unlink()
                except OSError:
                    pass
            QMessageBox.critical(self, "Ошибка переноса", f"Не удалось перенести базу данных:\n{error}")
