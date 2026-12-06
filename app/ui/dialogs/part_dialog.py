from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QDialog, QDialogButtonBox, QFormLayout, QLabel, QLineEdit,
    QMessageBox, QTextEdit, QVBoxLayout,
)

from app.core.database import SessionLocal
from app.services.part_service import InactivePartExists, PartService


class PartDialog(QDialog):
    """Dialog for creating or editing a part."""

    def __init__(self, part_id: int | None = None, parent=None):
        super().__init__(parent)
        self.part_id = part_id
        self.setWindowTitle("Новая запчасть" if part_id is None else "Редактирование запчасти")
        self.setMinimumWidth(470)
        self.setModal(True)
        self._setup_ui()
        if part_id is not None:
            self._load_part()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 22, 24, 20)
        form = QFormLayout()
        form.setSpacing(12)
        self.name_input = QLineEdit()
        self.name_input.setMaxLength(200)
        self.name_input.setPlaceholderText("Название запчасти")
        self.article_input = QLineEdit()
        self.article_input.setMaxLength(100)
        self.article_input.setPlaceholderText("Номер")
        self.description_input = QTextEdit()
        self.description_input.setPlaceholderText("Описание запчасти")
        self.description_input.setFixedHeight(110)
        form.addRow(self._label("Название *"), self.name_input)
        form.addRow(self._label("Номер"), self.article_input)
        form.addRow(self._label("Описание"), self.description_input)
        layout.addLayout(form)
        hint = QLabel("* Обязательное поле")
        hint.setObjectName("MutedText")
        layout.addWidget(hint)
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.button(QDialogButtonBox.StandardButton.Save).setText("Сохранить")
        buttons.button(QDialogButtonBox.StandardButton.Cancel).setText("Отмена")
        buttons.accepted.connect(self._save)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    @staticmethod
    def _label(text: str) -> QLabel:
        label = QLabel(text)
        label.setObjectName("FormLabel")
        return label

    def _load_part(self):
        try:
            with SessionLocal() as session:
                part = PartService(session).get_by_id(self.part_id)
                data = (part.name, part.article_number or "", part.description or "")
            self.name_input.setText(data[0])
            self.article_input.setText(data[1])
            self.description_input.setPlainText(data[2])
        except ValueError as error:
            QMessageBox.warning(self, "Ошибка", str(error))
            self.reject()

    def _save(self):
        data = {
            "name": self.name_input.text(),
            "article_number": self.article_input.text(),
            "description": self.description_input.toPlainText(),
        }
        try:
            with SessionLocal() as session:
                service = PartService(session)
                if self.part_id is None:
                    service.create(**data)
                else:
                    service.update(part_id=self.part_id, **data)
            self.accept()
        except InactivePartExists as error:
            answer = QMessageBox.question(
                self,
                "Запчасть уже удалена",
                f"Запчасть «{error.part_name}» с таким артикулом уже есть в базе, но помечена как удалённая.\n\nВосстановить её? Старый остаток будет сброшен до 0, история операций сохранится.",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No,
            )
            if answer == QMessageBox.StandardButton.Yes:
                try:
                    with SessionLocal() as session:
                        PartService(session).restore(error.part_id)
                    self.accept()
                except ValueError as restore_error:
                    QMessageBox.warning(self, "Не удалось восстановить запчасть", str(restore_error))
        except ValueError as error:
            QMessageBox.warning(self, "Не удалось сохранить запчасть", str(error))
