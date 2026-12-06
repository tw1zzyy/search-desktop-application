from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QAbstractItemView, QHBoxLayout, QHeaderView, QLabel, QLineEdit,
    QFileDialog, QMessageBox, QPushButton, QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget,
)

from app.core.database import SessionLocal
from app.services.part_service import PartService
from app.services.excel_service import ExcelService
from app.ui.dialogs.part_dialog import PartDialog


class PartsPage(QWidget):
    """Active parts catalog."""

    def __init__(self):
        super().__init__()
        self._setup_ui()
        self.load_parts()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(32, 28, 32, 28)
        layout.setSpacing(18)
        title = QLabel("Запчасти")
        title.setObjectName("PageTitle")
        layout.addWidget(title)
        toolbar = QHBoxLayout()
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Поиск по названию или номеру...")
        self.search_input.setClearButtonEnabled(True)
        self.search_input.textChanged.connect(self.load_parts)
        toolbar.addWidget(self.search_input, 1)
        for text, object_name, callback in [
            ("＋  Добавить", "PrimaryButton", self.add_part),
            ("Изменить", "SecondaryButton", self.edit_part),
            ("Удалить", "DangerButton", self.deactivate_part),
            ("Импорт Excel", "SecondaryButton", self.import_parts),
            ("Экспорт Excel", "SecondaryButton", self.export_parts),
        ]:
            button = QPushButton(text)
            button.setObjectName(object_name)
            button.clicked.connect(callback)
            toolbar.addWidget(button)
        layout.addLayout(toolbar)
        self.table = QTableWidget(0, 3)
        self.table.setHorizontalHeaderLabels(["Название", "Номер", "Количество"])
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setAlternatingRowColors(True)
        self.table.setShowGrid(False)
        self.table.verticalHeader().setVisible(False)
        self.table.verticalHeader().setDefaultSectionSize(43)
        header = self.table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        self.table.doubleClicked.connect(lambda index: self.edit_part())
        layout.addWidget(self.table, 1)
        self.status_label = QLabel()
        self.status_label.setObjectName("MutedText")
        layout.addWidget(self.status_label)

    def load_parts(self):
        try:
            with SessionLocal() as session:
                service = PartService(session)
                query = self.search_input.text().strip()
                parts = service.search(query) if query else service.get_all()
                rows = [(p.id, p.name, p.article_number or "—", p.inventory.quantity if p.inventory else 0) for p in parts]
            self.table.setRowCount(len(rows))
            for row, (part_id, name, article, quantity) in enumerate(rows):
                for column, value in enumerate((name, article, str(quantity))):
                    item = QTableWidgetItem(value)
                    if column == 0:
                        item.setData(Qt.ItemDataRole.UserRole, part_id)
                    if column == 2:
                        item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                    self.table.setItem(row, column, item)
            self.status_label.setText(f"Найдено запчастей: {len(rows)}")
        except Exception as error:
            QMessageBox.critical(self, "Ошибка загрузки", f"Не удалось загрузить каталог:\n{error}")

    def _selected_part_id(self):
        row = self.table.currentRow()
        item = self.table.item(row, 0) if row >= 0 else None
        return item.data(Qt.ItemDataRole.UserRole) if item else None

    def add_part(self):
        if PartDialog(parent=self).exec():
            self.load_parts()

    def edit_part(self):
        part_id = self._selected_part_id()
        if part_id is None:
            QMessageBox.information(self, "Выбор запчасти", "Сначала выберите запчасть в таблице.")
            return
        if PartDialog(part_id=part_id, parent=self).exec():
            self.load_parts()

    def deactivate_part(self):
        part_id = self._selected_part_id()
        if part_id is None:
            QMessageBox.information(self, "Выбор запчасти", "Сначала выберите запчасть в таблице.")
            return
        answer = QMessageBox.question(
            self, "Удалить запчасти",
            "Убрать выбранную запчасть из активного каталога? Запись и история останутся в базе.",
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

    def export_parts(self):
        file_path, _ = QFileDialog.getSaveFileName(
            self,
            "Экспорт запчастей",
            "zapchasti.xlsx",
            "Excel (*.xlsx)",
        )
        if not file_path:
            return
        try:
            with SessionLocal() as session:
                saved_path = ExcelService(session).export_parts(file_path)
            QMessageBox.information(
                self, "Экспорт завершён", f"Список запчастей сохранён:\n{saved_path}"
            )
        except Exception as error:
            QMessageBox.critical(self, "Ошибка экспорта", f"Не удалось экспортировать запчасти:\n{error}")

    def import_parts(self):
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Импорт запчастей",
            "",
            "Excel (*.xlsx)",
        )
        if not file_path:
            return

        answer = QMessageBox.question(
            self,
            "Импорт запчастей",
            "Будут добавлены только новые запчасти. Количество из колонки «Количество» будет установлено как начальный остаток и записано в историю. Существующие записи и остатки не изменятся. Продолжить?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if answer != QMessageBox.StandardButton.Yes:
            return

        try:
            with SessionLocal() as session:
                report = ExcelService(session).import_parts(file_path)
            self.load_parts()
            details = [
                f"Добавлено запчастей: {report.imported}",
                f"Пропущено строк: {report.skipped}",
            ]
            if report.errors:
                details.append("\nОшибки:")
                details.extend(report.errors[:12])
                if len(report.errors) > 12:
                    details.append(f"... и ещё {len(report.errors) - 12} ошибок.")
            message = "\n".join(details)
            if report.skipped:
                QMessageBox.warning(self, "Импорт завершён с замечаниями", message)
            else:
                QMessageBox.information(self, "Импорт завершён", message)
        except ValueError as error:
            QMessageBox.warning(self, "Не удалось импортировать файл", str(error))
        except Exception as error:
            QMessageBox.critical(self, "Ошибка импорта", f"Не удалось импортировать запчасти:\n{error}")

