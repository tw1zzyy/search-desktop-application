from openpyxl import Workbook, load_workbook
import pytest
from sqlalchemy import select

from app.models.inventory import Inventory
from app.models.part import Part
from app.services.excel_service import ExcelService
from app.services.inventory_service import InventoryService
from app.services.part_service import PartService


def test_export_parts_creates_excel_file(db_session, tmp_path):
    part = PartService(db_session).create(
        name="Тормозной диск", article_number="BR-100", description="Передний"
    )
    InventoryService(db_session).receive(part.id, 6, "Initial stock")

    path = ExcelService(db_session).export_parts(tmp_path / "parts.xlsx")

    workbook = load_workbook(path, data_only=True)
    sheet = workbook.active
    assert list(sheet.values) == [
        ("Название", "Артикул", "Описание", "Количество"),
        ("Тормозной диск", "BR-100", "Передний", 6),
    ]
    assert sheet.freeze_panes == "A2"
    workbook.close()


def test_export_inventory_and_movements(db_session, tmp_path):
    part = PartService(db_session).create(name="Brake Disc", article_number="BD-1")
    inventory_service = InventoryService(db_session)
    inventory_service.receive(part.id, 12, "Delivery")
    inventory_service.issue(part.id, 2, "Order")
    excel = ExcelService(db_session)

    inventory_path = excel.export_inventory(tmp_path / "inventory.xlsx")
    history_path = excel.export_movements(tmp_path / "history.xlsx")

    inventory_book = load_workbook(inventory_path, data_only=True)
    assert list(inventory_book.active.values) == [
        ("Название", "Артикул", "Количество"),
        ("Brake Disc", "BD-1", 10),
    ]
    inventory_book.close()

    history_book = load_workbook(history_path, data_only=True)
    history_rows = list(history_book.active.values)
    assert history_rows[0] == (
        "Дата и время", "Название", "Артикул", "Операция", "Количество",
        "Остаток после операции", "Комментарий",
    )
    assert history_rows[1][3:] == ("Выдача", 2, 10, "Order")
    assert history_rows[2][3:] == ("Поступление", 12, 12, "Delivery")
    history_book.close()


def test_import_parts_adds_new_parts_and_skips_invalid_or_duplicate_rows(
    db_session, tmp_path
):
    existing = PartService(db_session).create(
        name="Existing part", article_number="EX-1", description="Keep this"
    )
    inventory_service = InventoryService(db_session)
    inventory_service.receive(existing.id, 7, "Existing stock")

    workbook = Workbook()
    sheet = workbook.active
    sheet.append(["Название", "Артикул", "Описание", "Количество"])
    sheet.append(["New part", "NEW-1", "Imported description", 5])
    sheet.append(["Duplicate in DB", "ex-1", "Must be skipped", 9])
    sheet.append(["Duplicate in file", "NEW-1", "Must be skipped", 3])
    sheet.append([None, "NO-NAME", "Missing name", 2])
    sheet.append(["No article", None, "Optional article", None])
    file_path = tmp_path / "import.xlsx"
    workbook.save(file_path)
    workbook.close()

    report = ExcelService(db_session).import_parts(file_path)

    assert report.imported == 2
    assert report.skipped == 3
    assert len(report.errors) == 3

    parts = db_session.scalars(select(Part).order_by(Part.id)).all()
    assert len(parts) == 3
    assert parts[0].name == "Existing part"
    assert parts[0].description == "Keep this"
    assert db_session.scalar(
        select(Inventory.quantity).where(Inventory.part_id == existing.id)
    ) == 7

    new_part = next(part for part in parts if part.article_number == "NEW-1")
    no_article = next(part for part in parts if part.name == "No article")
    assert db_session.scalar(
        select(Inventory.quantity).where(Inventory.part_id == new_part.id)
    ) == 5
    assert db_session.scalar(
        select(Inventory.quantity).where(Inventory.part_id == no_article.id)
    ) == 0

    from app.models.stock_movement import MovementType, StockMovement
    imported_movement = db_session.scalar(
        select(StockMovement).where(StockMovement.inventory_id == db_session.scalar(
            select(Inventory.id).where(Inventory.part_id == new_part.id)
        ))
    )
    assert imported_movement is not None
    assert imported_movement.movement_type == MovementType.RECEIPT
    assert imported_movement.quantity == 5
    assert imported_movement.quantity_after == 5


def test_import_parts_requires_name_column(db_session, tmp_path):
    workbook = Workbook()
    workbook.active.append(["Артикул", "Описание"])
    file_path = tmp_path / "wrong-template.xlsx"
    workbook.save(file_path)
    workbook.close()

    with pytest.raises(ValueError, match="Название"):
        ExcelService(db_session).import_parts(file_path)


def test_import_parts_accepts_english_headers(db_session, tmp_path):
    workbook = Workbook()
    sheet = workbook.active
    sheet.append(["Name", "Article number", "Description"])
    sheet.append(["Oil Filter", "OF-1", "Engine"])
    file_path = tmp_path / "english.xlsx"
    workbook.save(file_path)
    workbook.close()

    report = ExcelService(db_session).import_parts(file_path)

    assert report.imported == 1
    part = db_session.scalar(select(Part).where(Part.article_number == "OF-1"))
    assert part is not None
    assert part.name == "Oil Filter"


def test_import_parts_rejects_invalid_quantities_without_importing_row(db_session, tmp_path):
    workbook = Workbook()
    sheet = workbook.active
    sheet.append(["Название", "Артикул", "Количество"])
    sheet.append(["Negative stock", "NEG-1", -1])
    sheet.append(["Fractional stock", "FRAC-1", 1.5])
    sheet.append(["Valid stock", "OK-1", 4])
    file_path = tmp_path / "invalid-quantities.xlsx"
    workbook.save(file_path)
    workbook.close()

    report = ExcelService(db_session).import_parts(file_path)

    assert report.imported == 1
    assert report.skipped == 2
    assert len(report.errors) == 2
    valid_part = db_session.scalar(select(Part).where(Part.article_number == "OK-1"))
    assert valid_part is not None
    assert db_session.scalar(
        select(Inventory.quantity).where(Inventory.part_id == valid_part.id)
    ) == 4
    assert db_session.scalar(select(Part).where(Part.article_number == "NEG-1")) is None
    assert db_session.scalar(select(Part).where(Part.article_number == "FRAC-1")) is None
