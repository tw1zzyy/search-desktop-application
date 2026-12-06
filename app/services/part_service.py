from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from app.models.part import Part
from app.models.inventory import Inventory
from app.models.stock_movement import StockMovement
from app.repositories.inventory_repository import InventoryRepository
from app.repositories.part_repository import PartRepository


class InactivePartExists(ValueError):
    def __init__(self, part_id: int, name: str):
        self.part_id = part_id
        self.part_name = name
        super().__init__(f"Запчасть с таким артикулом уже есть в удалённых. Её можно восстановить: {name}.")


class PartService:
    """Business logic for part management."""

    def __init__(self, session: Session) -> None:
        self.session = session
        self.part_repository = PartRepository(session)
        self.inventory_repository = InventoryRepository(session)

    def get_all(self, include_inactive: bool = False) -> list[Part]:
        return self.part_repository.get_all(include_inactive)

    def get_by_id(self, part_id: int) -> Part:
        part = self.part_repository.get_by_id(part_id)
        if part is None:
            raise ValueError("Запчасть не найдена.")
        return part

    def search(self, query: str, include_inactive: bool = False) -> list[Part]:
        query = query.strip()
        if not query:
            return []
        return self.part_repository.search(query, include_inactive)

    def create(
        self, name: str, article_number: str | None = None,
        description: str | None = None,
    ) -> Part:
        name = name.strip()
        article_number = self._normalize_optional_text(article_number)
        description = self._normalize_optional_text(description)
        self._validate_fields(name, article_number)
        if article_number:
            existing = self.part_repository.get_by_article_number(article_number)
            if existing is not None:
                if not existing.is_active:
                    raise InactivePartExists(existing.id, existing.name)
                raise ValueError("Запчасть с таким артикулом уже существует.")

        try:
            part = self.part_repository.create(name, article_number, description)
            self.session.flush()
            self.inventory_repository.create(part_id=part.id, quantity=0)
            self.session.commit()
            self.session.refresh(part)
            return part
        except IntegrityError as error:
            self.session.rollback()
            raise ValueError("Не удалось создать запчасть.") from error

    def update(
        self, part_id: int, name: str,
        article_number: str | None = None,
        description: str | None = None,
    ) -> Part:
        part = self.get_by_id(part_id)
        name = name.strip()
        article_number = self._normalize_optional_text(article_number)
        description = self._normalize_optional_text(description)
        self._validate_fields(name, article_number)
        if article_number:
            existing = self.part_repository.get_by_article_number(article_number)
            if existing is not None and existing.id != part_id:
                if not existing.is_active:
                    raise InactivePartExists(existing.id, existing.name)
                raise ValueError("Запчасть с таким артикулом уже существует.")
        self.part_repository.update(part, name, article_number, description)
        try:
            self.session.commit()
            self.session.refresh(part)
            return part
        except IntegrityError as error:
            self.session.rollback()
            raise ValueError("Не удалось обновить запчасть.") from error

    def deactivate(self, part_id: int) -> None:
        part = self.get_by_id(part_id)
        self.part_repository.deactivate(part)
        try:
            self.session.commit()
        except IntegrityError as error:
            self.session.rollback()
            raise ValueError("Не удалось деактивировать запчасть.") from error

    def permanently_delete(self, part_id: int) -> None:
        """Permanently delete an archived part and its inventory history."""
        part = self.get_by_id(part_id)
        if part.is_active:
            raise ValueError("Нельзя удалить активную запчасть навсегда. Сначала переместите её в архив.")

        try:
            inventory_id = self.session.scalar(
                select(Inventory.id).where(Inventory.part_id == part_id)
            )
            if inventory_id is not None:
                self.session.execute(
                    delete(StockMovement).where(StockMovement.inventory_id == inventory_id)
                )
                self.session.execute(
                    delete(Inventory).where(Inventory.id == inventory_id)
                )
            self.session.execute(delete(Part).where(Part.id == part_id))
            self.session.commit()
        except SQLAlchemyError as error:
            self.session.rollback()
            raise ValueError("Не удалось удалить запчасть навсегда. Изменения отменены.") from error

    def permanently_delete_all_archived(self) -> int:
        """Delete all archived parts and their inventory movement history."""
        archived_ids = list(self.session.scalars(
            select(Part.id).where(Part.is_active.is_(False))
        ).all())
        if not archived_ids:
            return 0

        try:
            inventory_ids = list(self.session.scalars(
                select(Inventory.id).where(Inventory.part_id.in_(archived_ids))
            ).all())
            if inventory_ids:
                self.session.execute(
                    delete(StockMovement).where(StockMovement.inventory_id.in_(inventory_ids))
                )
                self.session.execute(
                    delete(Inventory).where(Inventory.id.in_(inventory_ids))
                )
            self.session.execute(delete(Part).where(Part.id.in_(archived_ids)))
            self.session.commit()
            return len(archived_ids)
        except SQLAlchemyError as error:
            self.session.rollback()
            raise ValueError("Не удалось очистить архив. Изменения отменены.") from error

    def restore(self, part_id: int) -> Part:
        part = self.part_repository.get_by_id(part_id)
        if part is None:
            raise ValueError("Запчасть не найдена.")
        if part.is_active:
            return part
        part.is_active = True
        if part.inventory is not None:
            # Old stock is not reinstated; historical movements remain untouched.
            part.inventory.quantity = 0
        try:
            self.session.commit()
            self.session.refresh(part)
            return part
        except IntegrityError as error:
            self.session.rollback()
            raise ValueError("Не удалось восстановить запчасть.") from error

    @staticmethod
    def _validate_fields(name: str, article_number: str | None) -> None:
        if not name:
            raise ValueError("Название запчасти не может быть пустым.")
        if len(name) > 200:
            raise ValueError("Название запчасти не может превышать 200 символов.")
        if article_number is not None and len(article_number) > 100:
            raise ValueError("Артикул не может превышать 100 символов.")

    @staticmethod
    def _normalize_optional_text(value: str | None) -> str | None:
        if value is None:
            return None
        value = value.strip()
        return value or None
