from PySide6.QtWidgets import QHBoxLayout, QLabel, QMainWindow, QStackedWidget, QVBoxLayout, QWidget

from app.ui.pages.dashboard_page import DashboardPage
from app.ui.pages.parts_page import PartsPage
from app.ui.widgets.sidebar import Sidebar


class MainWindow(QMainWindow):
    """Main application window."""

    def __init__(self):
        super().__init__()
        self.setWindowTitle("Поисковик")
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
        self.pages.addWidget(DashboardPage())
        self.pages.addWidget(PartsPage())
        self.pages.addWidget(self._placeholder("Остатки", "Управление складскими остатками."))
        self.pages.addWidget(self._placeholder("История операций", "История поступлений и выдач."))
        self.page_indexes = {"dashboard": 0, "parts": 1, "inventory": 2, "history": 3}

    @staticmethod
    def _placeholder(title, description):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(32, 28, 32, 28)
        heading = QLabel(title)
        heading.setObjectName("PageTitle")
        subtitle = QLabel(description)
        subtitle.setObjectName("PageSubtitle")
        layout.addWidget(heading)
        layout.addWidget(subtitle)
        layout.addStretch()
        return page

    def change_page(self, page_id):
        index = self.page_indexes.get(page_id)
        if index is None:
            return
        self.pages.setCurrentIndex(index)
        if page_id == "dashboard":
            self.pages.widget(index).load_statistics()
