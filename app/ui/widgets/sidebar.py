from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import QButtonGroup, QLabel, QPushButton, QVBoxLayout, QWidget

from app.core.resources import resource_path


class Sidebar(QWidget):
    """Primary navigation sidebar."""

    page_changed = Signal(str)

    def __init__(self):
        super().__init__()
        self.setObjectName("Sidebar")
        self.setFixedWidth(235)
        self.buttons = {}
        self.button_group = QButtonGroup(self)
        self.button_group.setExclusive(True)
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 20, 16, 16)
        layout.setSpacing(5)
        layout.addSpacing(12)
        self._add_navigation_button(layout, "dashboard", "Главная")
        self._add_navigation_button(layout, "parts", "Запчасти")
        self._add_navigation_button(layout, "inventory", "Остатки")
        self._add_navigation_button(layout, "history", "История операций")
        self._add_navigation_button(layout, "database", "База данных")
        layout.addStretch()
        version = QLabel("Версия 0.1.0")
        version.setObjectName("MutedText")
        layout.addWidget(version)
        self.buttons["dashboard"].setChecked(True)

    def _add_navigation_button(self, layout, page_id, title):
        button = QPushButton(title)
        button.setObjectName("NavButton")
        button.setCheckable(True)
        button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.button_group.addButton(button)
        self.buttons[page_id] = button
        button.clicked.connect(lambda checked=False, key=page_id: self.page_changed.emit(key))
        layout.addWidget(button)
