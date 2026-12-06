from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, joinedload

from app.models.part import Part


class PartRepository:
    """Repository for part database operations."""

    def __init__(self, session: Session) -> None:
        self.session = session

    def get_all(self, include_inactive: bool = False) -> list[Part]:
        statement = (
            select(Part)
            .options(joinedload(Part.inventory))
            .order_by(Part.name)
        )
        if not include_inactive:
            statement = statement.where(Part.is_active.is_(True))
        return list(self.session.scalars(statement).unique().all())

    def get_by_id(self, part_id: int) -> Part | None:
        statement = (
            select(Part)
            .options(joinedload(Part.inventory))
            .where(Part.id == part_id)
        )
        return self.session.scalars(statement).unique().first()

    def search(self, query: str, include_inactive: bool = False) -> list[Part]:
        search_term = query.strip()
        if not search_term:
            return []

        escaped = (search_term.replace("\\", "\\\\")
                   .replace("%", "\\%").replace("_", "\\_"))
        pattern = f"%{escaped.casefold()}%"
        statement = (
            select(Part)
            .options(joinedload(Part.inventory))
            .where(or_(
                func.casefold(Part.name).like(pattern, escape="\\"),
                func.casefold(Part.article_number).like(pattern, escape="\\"),
            ))
            .order_by(Part.name)
        )
        if not include_inactive:
            statement = statement.where(Part.is_active.is_(True))
        return list(self.session.scalars(statement).unique().all())


    def get_by_article_number(self, article_number: str) -> Part | None:
        normalized = article_number.strip().casefold()
        if not normalized:
            return None
        statement = (
            select(Part)
            .options(joinedload(Part.inventory))
            .where(func.casefold(Part.article_number) == normalized)
        )
        return self.session.scalars(statement).unique().first()

    def create(
        self, name: str, article_number: str | None = None,
        description: str | None = None,
    ) -> Part:
        part = Part(name=name, article_number=article_number, description=description)
        self.session.add(part)
        return part

    def update(
        self, part: Part, name: str, article_number: str | None = None,
        description: str | None = None,
    ) -> Part:
        part.name = name
        part.article_number = article_number
        part.description = description
        return part

    def deactivate(self, part: Part) -> None:
        part.is_active = False
