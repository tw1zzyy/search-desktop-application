from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.part import Part
from app.repositories.inventory_repository import InventoryRepository
from app.repositories.part_repository import PartRepository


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
