
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.models.inventory import Inventory


class InventoryRepository:
    """Repository for inventory database operations."""

    def __init__(self, session: Session) -> None:
        self.session = session

    def get_all(self) -> list[Inventory]:
        """Return all inventory records with related parts."""

        statement = (
            select(Inventory)
            .options(joinedload(Inventory.part))
            .order_by(Inventory.id)
        )

        return list(self.session.scalars(statement).all())

    def get_by_id(self, inventory_id: int) -> Inventory | None:
        """Find an inventory record by its ID."""

        statement = (
            select(Inventory)
            .options(joinedload(Inventory.part))
            .where(Inventory.id == inventory_id)
        )

        return self.session.scalars(statement).first()

    def get_by_part_id(self, part_id: int) -> Inventory | None:
        """Find an inventory record by its part ID."""

        statement = (
            select(Inventory)
            .options(joinedload(Inventory.part))
            .where(Inventory.part_id == part_id)
        )

        return self.session.scalars(statement).first()

    def create(
        self,
        part_id: int,
        quantity: int = 0,
    ) -> Inventory:
        """Create an inventory record for a part."""

        inventory = Inventory(
            part_id=part_id,
            quantity=quantity,
        )

        self.session.add(inventory)

        return inventory
