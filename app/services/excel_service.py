from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from app.models.inventory import Inventory
from app.models.part import Part
from app.models.stock_movement import MovementType, StockMovement


@dataclass(frozen=True)
class ImportReport:
    imported: int
    skipped: int
    errors: list[str] = field(default_factory=list)


class ExcelService:
    """Import and export application data using Excel workbooks."""

    MAX_IMPORT_ROWS = 50_000

    def __init__(self, session: Session) -> None:
        self.session = session

    def export_parts(self, file_path: str | Path) -> Path:
        parts = self.session.scalars(
            select(Part)
            .options(joinedload(Part.inventory))
            .where(Part.is_active.is_(True))
            .order_by(Part.name)
        ).unique().all()
        rows = [
            (
                part.name,
                part.article_number or "",
                part.description or "",
                part.inventory.quantity if part.inventory else 0,
            )
            for part in parts
        ]
        return self._write_workbook(
            file_path,
            "Запчасти",
            ["Название", "Артикул", "Описание", "Количество"],
            rows,
            [32, 22, 60, 18],
        )

    def export_inventory(self, file_path: str | Path) -> Path:
        inventory_rows = self.session.scalars(
            select(Inventory)
            .join(Inventory.part)
            .options(joinedload(Inventory.part))
            .where(Part.is_active.is_(True))
            .order_by(Part.name)
        ).unique().all()
        rows = [
            (item.part.name, item.part.article_number or "", item.quantity)
            for item in inventory_rows
        ]
        return self._write_workbook(
            file_path,
            "Остатки",
            ["Название", "Артикул", "Количество"],
            rows,
            [32, 22, 18],
        )

    def export_movements(self, file_path: str | Path) -> Path:
        movements = self.session.scalars(
            select(StockMovement)
            .join(StockMovement.inventory)
            .join(Inventory.part)
            .options(
                joinedload(StockMovement.inventory).joinedload(Inventory.part)
            )
            .order_by(StockMovement.created_at.desc(), StockMovement.id.desc())
        ).unique().all()

        rows = []
        for movement in movements:
            part = movement.inventory.part
            movement_name = (
                "Поступление"
                if movement.movement_type == MovementType.RECEIPT
                else "Выдача"
            )
            rows.append(
                (
                    self._naive_datetime(movement.created_at),
                    part.name,
                    part.article_number or "",
                    movement_name,
                    movement.quantity,
                    movement.quantity_after,
                    movement.comment or "",
                )
            )

        return self._write_workbook(
            file_path,
            "История операций",
            [
                "Дата и время",
                "Название",
                "Артикул",
                "Операция",
                "Количество",
                "Остаток после операции",
                "Комментарий",
            ],
            rows,
            [22, 32, 22, 20, 16, 26, 48],
            date_column=1,
        )

    def import_parts(self, file_path: str | Path) -> ImportReport:
        """Import valid new parts; existing records and stock are never changed."""

        path = Path(file_path)
        if not path.is_file():
            raise ValueError("Файл не найден.")

        try:
            workbook = load_workbook(path, read_only=True, data_only=True)
        except Exception as error:
            raise ValueError("Не удалось открыть Excel-файл. Проверьте формат .xlsx.") from error

        try:
            worksheet = workbook.active
            rows = worksheet.iter_rows(values_only=True)
            header = next(rows, None)
            if not header:
                raise ValueError("Excel-файл пустой.")

            columns = self._resolve_import_columns(header)
            existing_articles = {
                value.casefold()
                for value in self.session.scalars(
                    select(Part.article_number).where(Part.article_number.is_not(None))
                ).all()
                if value
            }

            imported = 0
            skipped = 0
            errors: list[str] = []
            seen_in_file: set[str] = set()

            for row_number, values in enumerate(rows, start=2):
                if row_number - 1 > self.MAX_IMPORT_ROWS:
                    errors.append(
                        f"Превышен лимит: можно импортировать не более {self.MAX_IMPORT_ROWS} строк за раз."
                    )
                    break

                if not values or all(value is None or str(value).strip() == "" for value in values):
                    continue

                try:
                    name = self._cell_text(values, columns["name"], "Название")
                    article = self._optional_cell_text(values, columns.get("article"))
                    description = self._optional_cell_text(values, columns.get("description"))
                    quantity = self._cell_quantity(values, columns.get("quantity"))

                    if not name:
                        raise ValueError("не заполнено название")
                    if len(name) > 200:
                        raise ValueError("название длиннее 200 символов")
                    if article and len(article) > 100:
                        raise ValueError("артикул длиннее 100 символов")

                    if article:
                        article_key = article.casefold()
                        if article_key in seen_in_file:
                            raise ValueError(f"артикул '{article}' повторяется в файле")
                        seen_in_file.add(article_key)
                        if article_key in existing_articles:
                            raise ValueError(f"артикул '{article}' уже существует в базе")

                    part = Part(
                        name=name,
                        article_number=article,
                        description=description,
                        is_active=True,
                    )
                    self.session.add(part)
                    self.session.flush()

                    inventory = Inventory(part_id=part.id, quantity=quantity)
                    self.session.add(inventory)
                    self.session.flush()

                    # Keep the stock ledger consistent with the imported opening balance.
                    if quantity > 0:
                        self.session.add(
                            StockMovement(
                                inventory_id=inventory.id,
                                movement_type=MovementType.RECEIPT,
                                quantity=quantity,
                                quantity_after=quantity,
                                comment="Начальный остаток при импорте из Excel",
                            )
                        )
                    imported += 1
                    if article:
                        existing_articles.add(article.casefold())
                except ValueError as error:
                    skipped += 1
                    errors.append(f"Строка {row_number}: {error}.")

            self.session.commit()
            return ImportReport(imported=imported, skipped=skipped, errors=errors)
        except Exception:
            self.session.rollback()
            raise
        finally:
            workbook.close()

    @staticmethod
    def _resolve_import_columns(header: tuple[Any, ...]) -> dict[str, int | None]:
        normalized = {
            str(value).strip().casefold(): index
            for index, value in enumerate(header)
            if value is not None and str(value).strip()
        }
        aliases = {
            "name": ("название", "наименование", "name", "part name"),
            "article": ("артикул", "номер", "article", "article number"),
            "description": ("описание", "description"),
            "quantity": ("количество", "остаток", "quantity", "stock quantity", "stock"),
        }
        result: dict[str, int | None] = {}
        for field_name, names in aliases.items():
            result[field_name] = next(
                (normalized[name] for name in names if name in normalized),
                None,
            )
        if result["name"] is None:
            raise ValueError(
                "Не найдена обязательная колонка 'Название'. Используйте шаблон экспорта запчастей."
            )
        return result

    @staticmethod
    def _cell_quantity(values: tuple[Any, ...], index: int | None) -> int:
        """Read an optional non-negative integer stock quantity; blank means zero."""

        if index is None or index >= len(values) or values[index] is None:
            return 0

        value = values[index]
        if isinstance(value, bool):
            raise ValueError("количество должно быть целым неотрицательным числом")
        if isinstance(value, int):
            quantity = value
        elif isinstance(value, float) and value.is_integer():
            quantity = int(value)
        elif isinstance(value, str):
            normalized = value.strip().replace(" ", "")
            if not normalized:
                return 0
            if not normalized.isdigit():
                raise ValueError("количество должно быть целым неотрицательным числом")
            quantity = int(normalized)
        else:
            raise ValueError("количество должно быть целым неотрицательным числом")

        if quantity < 0:
            raise ValueError("количество не может быть отрицательным")
        return quantity

    @staticmethod
    def _cell_text(values: tuple[Any, ...], index: int | None, field_name: str) -> str:
        if index is None or index >= len(values):
            return ""
        value = values[index]
        if value is None:
            return ""
        if isinstance(value, float) and value.is_integer():
            value = int(value)
        return str(value).strip()

    @classmethod
    def _optional_cell_text(
        cls, values: tuple[Any, ...], index: int | None
    ) -> str | None:
        if index is None:
            return None
        value = cls._cell_text(values, index, "")
        return value or None

    @staticmethod
    def _naive_datetime(value: datetime | None) -> datetime | None:
        if value is None:
            return None
        return value.replace(tzinfo=None) if value.tzinfo else value

    @staticmethod
    def _write_workbook(
        file_path: str | Path,
        sheet_title: str,
        headers: list[str],
        rows: list[tuple[Any, ...]],
        widths: list[int],
        date_column: int | None = None,
    ) -> Path:
        path = Path(file_path)
        if path.suffix.casefold() != ".xlsx":
            path = path.with_suffix(".xlsx")
        path.parent.mkdir(parents=True, exist_ok=True)

        workbook = Workbook()
        worksheet = workbook.active
        worksheet.title = sheet_title[:31]
        worksheet.append(headers)

        for row in rows:
            worksheet.append(row)

        header_fill = PatternFill("solid", fgColor="26332D")
        for cell in worksheet[1]:
            cell.font = Font(bold=True, color="FFFFFF")
            cell.fill = header_fill
            cell.alignment = Alignment(vertical="center")
        worksheet.row_dimensions[1].height = 25
        worksheet.freeze_panes = "A2"
        worksheet.auto_filter.ref = worksheet.dimensions

        for index, width in enumerate(widths, start=1):
            worksheet.column_dimensions[get_column_letter(index)].width = width

        if date_column is not None:
            for row_index in range(2, worksheet.max_row + 1):
                worksheet.cell(row=row_index, column=date_column).number_format = "dd.mm.yyyy hh:mm:ss"

        workbook.save(path)
        workbook.close()
        return path
