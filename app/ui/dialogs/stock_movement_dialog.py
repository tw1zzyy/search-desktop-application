from PySide6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QLabel,
    QMessageBox,
    QSpinBox,
    QTextEdit,
    QVBoxLayout,
)


class StockMovementDialog(QDialog):
    """Collect data for a stock receipt or issue operation."""

    def __init__(
        self,
        part_name: str,
        current_quantity: int,
        movement_type: str,
        parent=None,
    ):
        super().__init__(parent)
        self.movement_type = movement_type
        self.current_quantity = current_quantity
        is_receipt = movement_type == "receipt"

        self.setWindowTitle(
            "Поступление запчастей" if is_receipt else "Выдача запчастей"
        )
        self.setMinimumWidth(440)
        self.setModal(True)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 22, 24, 20)
        layout.setSpacing(14)

        form = QFormLayout()
        form.setSpacing(12)

        self.part_label = QLabel(part_name)
        self.part_label.setWordWrap(True)

        self.quantity_label = QLabel(str(current_quantity))
        self.quantity_input = QSpinBox()
        self.quantity_input.setRange(1, 2_147_483_647)
        self.quantity_input.setValue(1)

        self.comment_input = QTextEdit()
        self.comment_input.setPlaceholderText("Комментарий к операции (необязательно)")
        self.comment_input.setFixedHeight(90)

        form.addRow("Запчасть", self.part_label)
        form.addRow("Текущий остаток", self.quantity_label)
        form.addRow("Количество *", self.quantity_input)
        form.addRow("Комментарий", self.comment_input)
        layout.addLayout(form)

        hint = QLabel("* Количество должно быть больше нуля")
        hint.setObjectName("MutedText")
        layout.addWidget(hint)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save
            | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.button(QDialogButtonBox.StandardButton.Save).setText(
            "Принять" if is_receipt else "Выдать"
        )
        buttons.button(QDialogButtonBox.StandardButton.Cancel).setText("Отмена")
        buttons.accepted.connect(self._validate_and_accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def _validate_and_accept(self):
        if (
            self.movement_type == "issue"
            and self.quantity_input.value() > self.current_quantity
        ):
            QMessageBox.warning(
                self,
                "Недостаточно запчастей",
                f"Доступно на складе: {self.current_quantity}.",
            )
            return
        self.accept()

    @property
    def quantity(self) -> int:
        return self.quantity_input.value()

    @property
    def comment(self) -> str | None:
        value = self.comment_input.toPlainText().strip()
        return value or None
