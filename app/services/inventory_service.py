from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.inventory import Inventory
from app.models.stock_movement import MovementType, StockMovement
from app.repositories.inventory_repository import InventoryRepository
from app.repositories.stock_movement_repository import StockMovementRepository


class InventoryService:
    """Business logic for inventory and stock movements."""

    def __init__(self, session: Session) -> None:
        self.session = session
        self.inventory_repository = InventoryRepository(session)
        self.movement_repository = StockMovementRepository(session)

    def get_all(self, search: str | None = None) -> list[Inventory]:
        """Return active inventory records, optionally searched by part."""

        return self.inventory_repository.get_all(search=search, active_only=True)

    def get_all_movements(
        self,
        movement_type: MovementType | None = None,
        search: str | None = None,
    ) -> list[StockMovement]:
        """Return movement history with optional type and part search filters."""

        return self.movement_repository.get_all(
            movement_type=movement_type,
            search=search,
        )

    def get_by_part_id(self, part_id: int) -> Inventory:
        inventory = self.inventory_repository.get_by_part_id(part_id)
        if inventory is None:
            raise ValueError("Складская запись для этой запчасти не найдена.")
        return inventory

    def get_history(self, part_id: int) -> list[StockMovement]:
        inventory = self.get_by_part_id(part_id)
        return self.movement_repository.get_by_inventory_id(inventory.id)

    def receive(
        self,
        part_id: int,
        quantity: int,
        comment: str | None = None,
    ) -> StockMovement:
        """Register incoming stock."""

        self._validate_quantity(quantity)
        inventory = self.get_by_part_id(part_id)
        comment = self._normalize_comment(comment)
        new_quantity = inventory.quantity + quantity
        inventory.quantity = new_quantity

        movement = self.movement_repository.create(
            inventory_id=inventory.id,
            movement_type=MovementType.RECEIPT,
            quantity=quantity,
            quantity_after=new_quantity,
            comment=comment,
        )
        try:
            self.session.commit()
            self.session.refresh(movement)
        except IntegrityError:
            self.session.rollback()
            raise ValueError("Не удалось зарегистрировать поступление.")
        return movement

    def issue(
        self,
        part_id: int,
        quantity: int,
        comment: str | None = None,
    ) -> StockMovement:
        """Register outgoing stock."""

        self._validate_quantity(quantity)
        inventory = self.get_by_part_id(part_id)
        comment = self._normalize_comment(comment)

        if inventory.quantity < quantity:
            raise ValueError(
                f"Недостаточно запчастей на складе. "
                f"Доступно: {inventory.quantity}, запрошено: {quantity}."
            )

        new_quantity = inventory.quantity - quantity
        inventory.quantity = new_quantity
        movement = self.movement_repository.create(
            inventory_id=inventory.id,
            movement_type=MovementType.ISSUE,
            quantity=quantity,
            quantity_after=new_quantity,
            comment=comment,
        )
        try:
            self.session.commit()
            self.session.refresh(movement)
        except IntegrityError:
            self.session.rollback()
            raise ValueError("Не удалось зарегистрировать выдачу.")
        return movement

    @staticmethod
    def _validate_quantity(quantity: int) -> None:
        if isinstance(quantity, bool) or not isinstance(quantity, int):
            raise ValueError("Количество должно быть целым числом.")
        if quantity <= 0:
            raise ValueError("Количество должно быть больше нуля.")

    @staticmethod
    def _normalize_comment(comment: str | None) -> str | None:
        if comment is None:
            return None
        comment = comment.strip()
        return comment or None
