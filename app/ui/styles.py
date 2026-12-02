
APP_STYLE = """
QMainWindow {
    background-color: #111315;
}

QWidget {
    color: #E5E7EB;
    font-family: "Segoe UI";
    font-size: 13px;
}

QWidget#Sidebar {
    background-color: #181B1F;
    border-right: 1px solid #292D32;
}

QLabel#Brand {
    color: #F9FAFB;
    font-size: 21px;
    font-weight: 700;
    padding: 8px 4px;
}

QLabel#BrandAccent {
    color: #35C98A;
}

QLabel#SidebarSection {
    color: #737B85;
    font-size: 10px;
    font-weight: 700;
    padding: 18px 10px 6px 10px;
}

QPushButton#NavButton {
    background-color: transparent;
    color: #A7ADB5;
    border: none;
    border-radius: 7px;
    text-align: left;
    padding: 11px 12px;
    font-size: 13px;
}

QPushButton#NavButton:hover {
    background-color: #24292E;
    color: #FFFFFF;
}

QPushButton#NavButton:checked {
    background-color: #233B32;
    color: #52D6A0;
    font-weight: 600;
}

QLabel#PageTitle {
    color: #F9FAFB;
    font-size: 25px;
    font-weight: 700;
}

QLabel#PageSubtitle {
    color: #858D97;
    font-size: 13px;
}

QFrame#StatCard {
    background-color: #191D21;
    border: 1px solid #2A3036;
    border-radius: 10px;
}

QLabel#StatTitle {
    color: #929AA4;
    font-size: 12px;
}

QLabel#StatValue {
    color: #F9FAFB;
    font-size: 27px;
    font-weight: 700;
}

QLabel#SectionTitle {
    color: #F3F4F6;
    font-size: 16px;
    font-weight: 600;
}

QFrame#ContentCard {
    background-color: #191D21;
    border: 1px solid #2A3036;
    border-radius: 10px;
}

QLabel#MutedText {
    color: #858D97;
    font-size: 12px;
}

QLineEdit, QComboBox, QTextEdit, QSpinBox {
    background-color: #20252A;
    color: #E5E7EB;
    border: 1px solid #343B43;
    border-radius: 6px;
    padding: 9px;
    selection-background-color: #267A59;
}

QLineEdit:focus, QComboBox:focus, QTextEdit:focus, QSpinBox:focus {
    border: 1px solid #35C98A;
}

QComboBox::drop-down {
    border: none;
    width: 25px;
}

QTableWidget {
    background-color: #191D21;
    alternate-background-color: #1D2227;
    color: #E5E7EB;
    border: 1px solid #2A3036;
    border-radius: 8px;
    gridline-color: #2A3036;
    selection-background-color: #254637;
    selection-color: #FFFFFF;
}

QHeaderView::section {
    background-color: #20252A;
    color: #A7ADB5;
    border: none;
    border-bottom: 1px solid #343B43;
    padding: 11px 8px;
    font-weight: 600;
}

QPushButton#PrimaryButton {
    background-color: #23845D;
    color: #FFFFFF;
    border: none;
    border-radius: 6px;
    padding: 10px 16px;
    font-weight: 600;
}

QPushButton#PrimaryButton:hover {
    background-color: #2B9A6E;
}

QPushButton#SecondaryButton {
    background-color: #252B30;
    color: #D1D5DB;
    border: 1px solid #363E45;
    border-radius: 6px;
    padding: 9px 14px;
}

QPushButton#SecondaryButton:hover {
    background-color: #30383F;
}

QPushButton#DangerButton {
    background-color: #422729;
    color: #FCA5A5;
    border: 1px solid #65383B;
    border-radius: 6px;
    padding: 9px 14px;
}

QPushButton#DangerButton:hover {
    background-color: #583034;
}

QLabel#FormLabel {
    color: #A7ADB5;
    font-size: 12px;
    font-weight: 600;
}

QTableWidget::item {
    padding-left: 10px;
    padding-right: 10px;
}
"""
