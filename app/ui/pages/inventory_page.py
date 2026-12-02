from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QAbstractItemView,
    QFileDialog,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from app.core.database import SessionLocal
from app.services.inventory_service import InventoryService
from app.services.excel_service import ExcelService
from app.ui.dialogs.stock_movement_dialog import StockMovementDialog


class InventoryPage(QWidget):
    """Current stock balances and quick stock operations."""

    def __init__(self):
        super().__init__()
        self._setup_ui()
        self.load_inventory()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(32, 28, 32, 28)
        layout.setSpacing(18)

        title = QLabel("Складские остатки")
        title.setObjectName("PageTitle")
        layout.addWidget(title)

        toolbar = QHBoxLayout()
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Поиск по названию или артикулу...")
        self.search_input.setClearButtonEnabled(True)
        self.search_input.textChanged.connect(self.load_inventory)
        toolbar.addWidget(self.search_input, 1)

        receive_button = QPushButton("＋  Поступление")
        receive_button.setObjectName("PrimaryButton")
        receive_button.clicked.connect(lambda: self.open_movement("receipt"))
        toolbar.addWidget(receive_button)

        issue_button = QPushButton("−  Выдача")
        issue_button.setObjectName("SecondaryButton")
        issue_button.clicked.connect(lambda: self.open_movement("issue"))
        toolbar.addWidget(issue_button)

        export_button = QPushButton("Экспорт Excel")
        export_button.setObjectName("SecondaryButton")
        export_button.clicked.connect(self.export_inventory)
        toolbar.addWidget(export_button)

        layout.addLayout(toolbar)

        self.table = QTableWidget(0, 3)
        self.table.setHorizontalHeaderLabels(["Запчасть", "Артикул", "Остаток"])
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

        layout.addWidget(self.table, 1)

        self.status_label = QLabel()
        self.status_label.setObjectName("MutedText")
        layout.addWidget(self.status_label)

    def load_inventory(self):
        try:
            with SessionLocal() as session:
                rows = InventoryService(session).get_all(
                    search=self.search_input.text()
                )
                data = [
                    (
                        item.part_id,
                        item.part.name,
                        item.part.article_number or "—",
                        item.quantity,
                    )
                    for item in rows
                    if item.part is not None
                ]

            self.table.setRowCount(len(data))
            for row, (part_id, name, article, quantity) in enumerate(data):
                values = (name, article, str(quantity))
                for column, value in enumerate(values):
                    cell = QTableWidgetItem(value)
                    if column == 0:
                        cell.setData(Qt.ItemDataRole.UserRole, part_id)
                    if column == 2:
                        cell.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                    self.table.setItem(row, column, cell)

            self.status_label.setText(f"Позиций на складе: {len(data)}")
        except Exception as error:
            QMessageBox.critical(
                self,
                "Ошибка загрузки",
                f"Не удалось загрузить складские остатки:\n{error}",
            )

    def _selected_part_id(self) -> int | None:
        row = self.table.currentRow()
        item = self.table.item(row, 0) if row >= 0 else None
        return item.data(Qt.ItemDataRole.UserRole) if item else None

    def open_movement(self, movement_type: str):
        part_id = self._selected_part_id()
        if part_id is None:
            QMessageBox.information(
                self,
                "Выбор запчасти",
                "Сначала выберите запчасть в таблице.",
            )
            return

        try:
            with SessionLocal() as session:
                inventory = InventoryService(session).get_by_part_id(part_id)
                part_name = inventory.part.name
                current_quantity = inventory.quantity

            dialog = StockMovementDialog(
                part_name=part_name,
                current_quantity=current_quantity,
                movement_type=movement_type,
                parent=self,
            )
            if dialog.exec() != StockMovementDialog.DialogCode.Accepted:
                return

            with SessionLocal() as session:
                service = InventoryService(session)
                if movement_type == "receipt":
                    service.receive(part_id, dialog.quantity, dialog.comment)
                    success_text = "Поступление успешно зарегистрировано."
                else:
                    service.issue(part_id, dialog.quantity, dialog.comment)
                    success_text = "Выдача успешно зарегистрирована."

            self.load_inventory()
            QMessageBox.information(self, "Операция выполнена", success_text)
        except ValueError as error:
            QMessageBox.warning(self, "Не удалось выполнить операцию", str(error))
        except Exception as error:
            QMessageBox.critical(
                self,
                "Ошибка",
                f"Не удалось выполнить складскую операцию:\n{error}",
            )

    def export_inventory(self):
        file_path, _ = QFileDialog.getSaveFileName(
            self, "Экспорт складских остатков", "skladskie-ostatki.xlsx", "Excel (*.xlsx)"
        )
        if not file_path:
            return
        try:
            with SessionLocal() as session:
                saved_path = ExcelService(session).export_inventory(file_path)
            QMessageBox.information(
                self, "Экспорт завершён", f"Складские остатки сохранены:\n{saved_path}"
            )
        except Exception as error:
            QMessageBox.critical(
                self, "Ошибка экспорта", f"Не удалось экспортировать остатки:\n{error}"
            )

