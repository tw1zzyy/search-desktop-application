from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QAbstractItemView,
    QFileDialog,
    QPushButton,
    QComboBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMessageBox,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from app.core.database import SessionLocal
from app.models.stock_movement import MovementType
from app.services.inventory_service import InventoryService
from app.services.excel_service import ExcelService


class HistoryPage(QWidget):
    """Searchable history of all stock receipts and issues."""

    def __init__(self):
        super().__init__()
        self._setup_ui()
        self.load_movements()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(32, 28, 32, 28)
        layout.setSpacing(18)

        title = QLabel("История операций")
        title.setObjectName("PageTitle")
        layout.addWidget(title)

        toolbar = QHBoxLayout()
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Поиск по названию или артикулу...")
        self.search_input.setClearButtonEnabled(True)
        self.search_input.textChanged.connect(self.load_movements)
        toolbar.addWidget(self.search_input, 1)

        self.type_filter = QComboBox()
        self.type_filter.addItem("Все операции", None)
        self.type_filter.addItem("Поступления", MovementType.RECEIPT)
        self.type_filter.addItem("Выдачи", MovementType.ISSUE)
        self.type_filter.currentIndexChanged.connect(self.load_movements)
        self.type_filter.setMinimumWidth(160)
        toolbar.addWidget(self.type_filter)

        export_button = QPushButton("Экспорт Excel")
        export_button.setObjectName("SecondaryButton")
        export_button.clicked.connect(self.export_movements)
        toolbar.addWidget(export_button)

        layout.addLayout(toolbar)

        self.table = QTableWidget(0, 7)
        self.table.setHorizontalHeaderLabels([
            "Дата и время",
            "Запчасть",
            "Артикул",
            "Операция",
            "Количество",
            "Остаток",
            "Комментарий",
        ])
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setAlternatingRowColors(True)
        self.table.setShowGrid(False)
        self.table.verticalHeader().setVisible(False)
        self.table.verticalHeader().setDefaultSectionSize(43)

        header = self.table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(4, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(5, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(6, QHeaderView.ResizeMode.Stretch)

        layout.addWidget(self.table, 1)

        self.status_label = QLabel()
        self.status_label.setObjectName("MutedText")
        layout.addWidget(self.status_label)

    def load_movements(self):
        try:
            movement_type = self.type_filter.currentData()
            search = self.search_input.text()

            with SessionLocal() as session:
                movements = InventoryService(session).get_all_movements(
                    movement_type=movement_type,
                    search=search,
                )
                rows = []
                for movement in movements:
                    inventory = movement.inventory
                    part = inventory.part
                    is_receipt = movement.movement_type == MovementType.RECEIPT
                    rows.append((
                        movement.created_at.strftime("%d.%m.%Y %H:%M"),
                        part.name,
                        part.article_number or "—",
                        "Поступление" if is_receipt else "Выдача",
                        f"+{movement.quantity}" if is_receipt else f"−{movement.quantity}",
                        str(movement.quantity_after),
                        movement.comment or "—",
                    ))

            self.table.setRowCount(len(rows))
            for row, values in enumerate(rows):
                for column, value in enumerate(values):
                    cell = QTableWidgetItem(value)
                    if column in (4, 5):
                        cell.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                    self.table.setItem(row, column, cell)

            self.status_label.setText(f"Операций найдено: {len(rows)}")
        except Exception as error:
            QMessageBox.critical(
                self,
                "Ошибка загрузки",
                f"Не удалось загрузить историю операций:\n{error}",
            )

    def export_movements(self):
        file_path, _ = QFileDialog.getSaveFileName(
            self, "Экспорт истории операций", "istoriya-operatsiy.xlsx", "Excel (*.xlsx)"
        )
        if not file_path:
            return
        try:
            with SessionLocal() as session:
                saved_path = ExcelService(session).export_movements(file_path)
            QMessageBox.information(
                self, "Экспорт завершён", f"История операций сохранена:\n{saved_path}"
            )
        except Exception as error:
            QMessageBox.critical(
                self, "Ошибка экспорта", f"Не удалось экспортировать историю:\n{error}"
            )

