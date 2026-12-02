
import pytest

from app.models.stock_movement import MovementType
from app.services.inventory_service import InventoryService
from app.services.part_service import PartService


def create_test_part(db_session):
    """Create a part with an initial inventory record."""

    return PartService(db_session).create(name="Brake Disc")


def test_receive_stock(db_session):
    part = create_test_part(db_session)
    service = InventoryService(db_session)

    movement = service.receive(
        part_id=part.id,
        quantity=10,
        comment="Initial delivery",
    )

    inventory = service.get_by_part_id(part.id)

    assert inventory.quantity == 10
    assert movement.quantity == 10
    assert movement.quantity_after == 10
    assert movement.movement_type == MovementType.RECEIPT


def test_issue_stock(db_session):
    part = create_test_part(db_session)
    service = InventoryService(db_session)

    service.receive(part.id, 10)
    movement = service.issue(part.id, 4)

    inventory = service.get_by_part_id(part.id)

    assert inventory.quantity == 6
    assert movement.quantity == 4
    assert movement.quantity_after == 6
    assert movement.movement_type == MovementType.ISSUE


def test_issue_more_than_available(db_session):
    part = create_test_part(db_session)
    service = InventoryService(db_session)

    service.receive(part.id, 5)

    with pytest.raises(ValueError, match="Недостаточно"):
        service.issue(part.id, 10)

    inventory = service.get_by_part_id(part.id)

    assert inventory.quantity == 5
    assert len(service.get_history(part.id)) == 1


@pytest.mark.parametrize("quantity", [0, -1])
def test_reject_invalid_quantity(db_session, quantity):
    part = create_test_part(db_session)
    service = InventoryService(db_session)

    with pytest.raises(ValueError, match="больше нуля"):
        service.receive(part.id, quantity)

    inventory = service.get_by_part_id(part.id)

    assert inventory.quantity == 0
    assert service.get_history(part.id) == []


def test_reject_non_integer_quantity(db_session):
    part = create_test_part(db_session)
    service = InventoryService(db_session)

    with pytest.raises(ValueError, match="целым числом"):
        service.receive(part.id, 1.5)

    assert service.get_by_part_id(part.id).quantity == 0


def test_movement_history(db_session):
    part = create_test_part(db_session)
    service = InventoryService(db_session)

    service.receive(part.id, 10, "Delivery")
    service.issue(part.id, 3, "Customer order")

    history = service.get_history(part.id)

    assert len(history) == 2
    assert history[0].movement_type == MovementType.ISSUE
    assert history[1].movement_type == MovementType.RECEIPT


def test_reject_issue_from_empty_inventory(db_session):
    part = create_test_part(db_session)
    service = InventoryService(db_session)

    with pytest.raises(ValueError, match="Недостаточно"):
        service.issue(part.id, 1)

    assert service.get_by_part_id(part.id).quantity == 0
    assert service.get_history(part.id) == []


def test_get_all_inventory_searches_by_part_name_and_article(db_session):
    parts = PartService(db_session)
    parts.create(name="Тормозной диск", article_number="BR-100")
    parts.create(name="Масляный фильтр", article_number="OF-200")

    service = InventoryService(db_session)

    assert [item.part.name for item in service.get_all(search="тормоз")] == [
        "Тормозной диск"
    ]
    assert [item.part.name for item in service.get_all(search="of-200")] == [
        "Масляный фильтр"
    ]


def test_get_all_inventory_excludes_deactivated_parts(db_session):
    part_service = PartService(db_session)
    active = part_service.create(name="Active part")
    inactive = part_service.create(name="Inactive part")
    part_service.deactivate(inactive.id)

    inventory = InventoryService(db_session).get_all()

    assert [item.part_id for item in inventory] == [active.id]


def test_get_all_movements_filters_by_type_and_part_search(db_session):
    part_service = PartService(db_session)
    brake = part_service.create(name="Brake Disc", article_number="BD-1")
    part_service.create(name="Oil Filter", article_number="OF-1")

    service = InventoryService(db_session)
    service.receive(brake.id, 8, "Delivery")
    service.issue(brake.id, 2, "Customer")
    all_movements = service.get_all_movements()

    assert len(all_movements) == 2
    assert len(service.get_all_movements(MovementType.RECEIPT)) == 1
    assert len(service.get_all_movements(MovementType.ISSUE, search="brake")) == 1
    assert len(service.get_all_movements(search="BD-1")) == 2
    assert service.get_all_movements(search="not found") == []


def test_movement_search_escapes_like_wildcards(db_session):
    part = PartService(db_session).create(
        name="Part 100% complete",
        article_number="A_100",
    )
    service = InventoryService(db_session)
    service.receive(part.id, 3)

    assert len(service.get_all_movements(search="100%")) == 1
    assert len(service.get_all_movements(search="A_100")) == 1
    assert service.get_all_movements(search="100X") == []
