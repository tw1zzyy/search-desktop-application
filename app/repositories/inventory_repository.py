from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, joinedload

from app.models.inventory import Inventory
from app.models.part import Part


class InventoryRepository:
    """Repository for inventory database operations."""

    def __init__(self, session: Session) -> None:
        self.session = session

    def get_all(
        self,
        search: str | None = None,
        active_only: bool = True,
    ) -> list[Inventory]:
        """Return inventory records with related parts, optionally filtered."""

        statement = (
            select(Inventory)
            .join(Inventory.part)
            .options(joinedload(Inventory.part))
            .order_by(Part.name)
        )

        if active_only:
            statement = statement.where(Part.is_active.is_(True))

        search_term = (search or "").strip()
        if search_term:
            escaped = (
                search_term.replace("\\", "\\\\")
                .replace("%", "\\%")
                .replace("_", "\\_")
            )
            pattern = f"%{escaped.casefold()}%"
            statement = statement.where(
                or_(
                    func.casefold(Part.name).like(pattern, escape="\\"),
                    func.casefold(Part.article_number).like(pattern, escape="\\"),
                )
            )

        return list(self.session.scalars(statement).unique().all())

    def get_by_id(self, inventory_id: int) -> Inventory | None:
        statement = (
            select(Inventory)
            .options(joinedload(Inventory.part))
            .where(Inventory.id == inventory_id)
        )
        return self.session.scalars(statement).first()

    def get_by_part_id(self, part_id: int) -> Inventory | None:
        statement = (
            select(Inventory)
            .options(joinedload(Inventory.part))
            .where(Inventory.part_id == part_id)
        )
        return self.session.scalars(statement).first()

    def create(self, part_id: int, quantity: int = 0) -> Inventory:
        inventory = Inventory(part_id=part_id, quantity=quantity)
        self.session.add(inventory)
        return inventory
