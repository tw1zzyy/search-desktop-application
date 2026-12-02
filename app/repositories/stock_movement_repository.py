
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, joinedload

from app.models.inventory import Inventory
from app.models.stock_movement import StockMovement, MovementType
from app.models.part import Part


class StockMovementRepository:
    """Repository for stock movement database operations."""

    def __init__(self, session: Session) -> None:
        self.session = session

    def get_all(
        self,
        movement_type: MovementType | None = None,
        search: str | None = None,
    ) -> list[StockMovement]:
        """Return all movements, optionally filtered by type and part details."""

        statement = (
            select(StockMovement)
            .join(StockMovement.inventory)
            .join(Inventory.part)
            .options(
                joinedload(StockMovement.inventory)
                .joinedload(Inventory.part)
            )
        )

        if movement_type is not None:
            statement = statement.where(
                StockMovement.movement_type == movement_type
            )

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

        statement = statement.order_by(
            StockMovement.created_at.desc(),
            StockMovement.id.desc(),
        )
        return list(self.session.scalars(statement).unique().all())

    def get_by_id(
        self,
        movement_id: int,
    ) -> StockMovement | None:
        """Find a stock movement by its ID."""

        statement = (
            select(StockMovement)
            .options(
                joinedload(StockMovement.inventory)
                .joinedload(Inventory.part)
            )
            .where(StockMovement.id == movement_id)
        )

        return self.session.scalars(statement).first()

    def get_by_inventory_id(
        self,
        inventory_id: int,
    ) -> list[StockMovement]:
        """Return movement history for a specific inventory record."""

        statement = (
            select(StockMovement)
            .where(StockMovement.inventory_id == inventory_id)
            .order_by(
                StockMovement.created_at.desc(),
                StockMovement.id.desc(),
            )
        )

        return list(self.session.scalars(statement).all())

    def get_by_part_id(
        self,
        part_id: int,
    ) -> list[StockMovement]:
        """Return movement history for a specific part."""

        statement = (
            select(StockMovement)
            .join(StockMovement.inventory)
            .where(Inventory.part_id == part_id)
            .order_by(
                StockMovement.created_at.desc(),
                StockMovement.id.desc(),
            )
        )

        return list(self.session.scalars(statement).all())

    def get_by_type(
        self,
        movement_type: MovementType,
    ) -> list[StockMovement]:
        """Return movements filtered by their type."""

        statement = (
            select(StockMovement)
            .where(StockMovement.movement_type == movement_type)
            .order_by(
                StockMovement.created_at.desc(),
                StockMovement.id.desc(),
            )
        )

        return list(self.session.scalars(statement).all())

    def create(
        self,
        inventory_id: int,
        movement_type: MovementType,
        quantity: int,
        quantity_after: int,
        comment: str | None = None,
    ) -> StockMovement:
        """Create a stock movement record."""

        movement = StockMovement(
            inventory_id=inventory_id,
            movement_type=movement_type,
            quantity=quantity,
            quantity_after=quantity_after,
            comment=comment,
        )

        self.session.add(movement)

        return movement
