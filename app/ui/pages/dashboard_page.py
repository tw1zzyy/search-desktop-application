from sqlalchemy import func, select
from PySide6.QtWidgets import QFrame, QGridLayout, QLabel, QVBoxLayout, QWidget

from app.core.database import SessionLocal
from app.models import Inventory, Part


class DashboardPage(QWidget):
    """Compact warehouse overview."""

    def __init__(self):
        super().__init__()
        self._setup_ui()
        self.load_statistics()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(32, 28, 32, 28)
        layout.setSpacing(18)
        title = QLabel("Главная")
        title.setObjectName("PageTitle")
        layout.addWidget(title)
        grid = QGridLayout()
        grid.setSpacing(16)
        self.values = {}
        for index, (key, caption) in enumerate([
            ("parts", "Всего запчастей"),
            ("quantity", "Единиц на складе"),
        ]):
            card = QFrame()
            card.setObjectName("StatCard")
            card.setMinimumHeight(125)
            card_layout = QVBoxLayout(card)
            card_layout.setContentsMargins(20, 17, 20, 17)
            label = QLabel(caption)
            label.setObjectName("StatTitle")
            value = QLabel("—")
            value.setObjectName("StatValue")
            self.values[key] = value
            card_layout.addWidget(label)
            card_layout.addWidget(value)
            card_layout.addStretch()
            grid.addWidget(card, 0, index)
        layout.addLayout(grid)
        layout.addStretch()

    def load_statistics(self):
        with SessionLocal() as session:
            parts_count = session.scalar(
                select(func.count(Part.id)).where(Part.is_active.is_(True))
            ) or 0
            quantity = session.scalar(
                select(func.coalesce(func.sum(Inventory.quantity), 0))
                .join(Part, Inventory.part_id == Part.id)
                .where(Part.is_active.is_(True))
            ) or 0
        self.values["parts"].setText(f"{parts_count:,}".replace(",", " "))
        self.values["quantity"].setText(f"{quantity:,}".replace(",", " "))
