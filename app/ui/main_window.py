from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QHBoxLayout, QMainWindow, QStackedWidget, QWidget

from app.core.resources import resource_path

from app.ui.pages.database_page import DatabasePage
from app.ui.pages.dashboard_page import DashboardPage
from app.ui.pages.history_page import HistoryPage
from app.ui.pages.inventory_page import InventoryPage
from app.ui.pages.parts_page import PartsPage
from app.ui.widgets.sidebar import Sidebar


class MainWindow(QMainWindow):
    """Main application window."""

    def __init__(self):
        super().__init__()
        self.setWindowTitle("TruckParts Manager")
        self.setWindowIcon(QIcon(str(resource_path("app/assets/logo.ico"))))
        self.setMinimumSize(1100, 700)
        self.resize(1350, 850)

        self.sidebar = Sidebar()
        self.pages = QStackedWidget()
        self._setup_pages()

        central = QWidget()
        layout = QHBoxLayout(central)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.addWidget(self.sidebar)
        layout.addWidget(self.pages, 1)
        self.setCentralWidget(central)

        self.sidebar.page_changed.connect(self.change_page)

    def _setup_pages(self):
        self.dashboard_page = DashboardPage()
        self.parts_page = PartsPage()
        self.inventory_page = InventoryPage()
        self.history_page = HistoryPage()
        self.database_page = DatabasePage()

        self.pages.addWidget(self.dashboard_page)
        self.pages.addWidget(self.parts_page)
        self.pages.addWidget(self.inventory_page)
        self.pages.addWidget(self.history_page)
        self.pages.addWidget(self.database_page)

        self.page_indexes = {
            "dashboard": 0,
            "parts": 1,
            "inventory": 2,
            "history": 3,
            "database": 4,
        }

    def change_page(self, page_id):
        index = self.page_indexes.get(page_id)
        if index is None:
            return

        self.pages.setCurrentIndex(index)

        refresh_actions = {
            "dashboard": self.dashboard_page.load_statistics,
            "parts": self.parts_page.load_parts,
            "inventory": self.inventory_page.load_inventory,
            "history": self.history_page.load_movements,
            "database": self.database_page.load_parts,
        }
        refresh_actions[page_id]()
