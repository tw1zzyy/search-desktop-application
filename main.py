
import sys

from PySide6.QtWidgets import QApplication

from app.ui.styles import APP_STYLE


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("TruckParts Manager")
    app.setStyle("Fusion")
    app.setStyleSheet(APP_STYLE)

    from app.core.database_setup import choose_database_on_first_start
    if not choose_database_on_first_start():
        return

    from app.ui.main_window import MainWindow
    window = MainWindow()
    window.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
