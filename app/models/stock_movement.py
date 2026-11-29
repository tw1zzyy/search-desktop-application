
from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import TYPE_CHECKING

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    Enum as SQLAlchemyEnum,
    ForeignKey,
    Index,
    Integer,
    Text,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base

if TYPE_CHECKING:
    from app.models.inventory import Inventory


class MovementType(str, Enum):
    RECEIPT = "receipt"
    ISSUE = "issue"


class StockMovement(Base):
    __tablename__ = "stock_movements"

    id: Mapped[int] = mapped_column(primary_key=True)

    inventory_id: Mapped[int] = mapped_column(
        ForeignKey("inventory.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )

    movement_type: Mapped[MovementType] = mapped_column(
        SQLAlchemyEnum(
            MovementType,
            name="movement_type",
            native_enum=False,
            values_callable=lambda enum_class: [
                item.value for item in enum_class
            ],
        ),
        nullable=False,
    )

    quantity: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    quantity_after: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    comment: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    inventory: Mapped[Inventory] = relationship(
        back_populates="movements",
    )

    __table_args__ = (
        CheckConstraint(
            "quantity > 0",
            name="ck_stock_movements_quantity_positive",
        ),
        CheckConstraint(
            "quantity_after >= 0",
            name="ck_stock_movements_quantity_after_non_negative",
        ),
        Index(
            "ix_stock_movements_created_at",
            "created_at",
        ),
    )

    def __repr__(self) -> str:
        return (
            f"StockMovement(id={self.id}, "
            f"type={self.movement_type.value}, "
            f"quantity={self.quantity})"
        )
