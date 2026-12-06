import pytest

from app.repositories.inventory_repository import InventoryRepository
from app.services.part_service import PartService


def test_create_part_with_inventory(db_session):
    part = PartService(db_session).create(
        name="Brake Disc", article_number="BD-001", description="Front axle"
    )
    assert part.id is not None
    assert part.name == "Brake Disc"
    assert part.article_number == "BD-001"
    assert part.description == "Front axle"
    inventory = InventoryRepository(db_session).get_by_part_id(part.id)
    assert inventory is not None
    assert inventory.quantity == 0


def test_create_part_with_empty_name(db_session):
    with pytest.raises(ValueError, match="Название запчасти"):
        PartService(db_session).create(name="   ")


def test_search_parts(db_session):
    service = PartService(db_session)
    service.create(name="Brake Disc")
    service.create(name="Oil Filter")
    results = service.search("Brake")
    assert len(results) == 1
    assert results[0].name == "Brake Disc"


def test_search_with_empty_query(db_session):
    service = PartService(db_session)
    service.create(name="Brake Disc")
    assert service.search("   ") == []


def test_update_part(db_session):
    service = PartService(db_session)
    part = service.create(name="Brake Disc")
    updated = service.update(part_id=part.id, name="Front Brake Disc", article_number="BD-002")
    assert updated.name == "Front Brake Disc"
    assert updated.article_number == "BD-002"


def test_deactivate_part(db_session):
    service = PartService(db_session)
    part = service.create(name="Brake Disc")
    service.deactivate(part.id)
    assert part.is_active is False
    assert service.get_all() == []
    assert len(service.get_all(include_inactive=True)) == 1


@pytest.mark.parametrize("query", ["ТОРМОЗНОЙ", "тормозной", "Тормозной", "АРТ-001", "арт-001"])
def test_search_is_case_insensitive_for_cyrillic_and_latin(db_session, query):
    service = PartService(db_session)
    service.create(name="Тормозной Диск", article_number="Арт-001")
    results = service.search(query)
    assert len(results) == 1
    assert results[0].name == "Тормозной Диск"


@pytest.mark.parametrize(
    ("part_name", "query"),
    [("Filter 100%", "100%"), ("Filter 100_", "100_"), (r"Filter 100\\ABC", r"100\\ABC")],
)
def test_search_treats_like_wildcards_as_literal_characters(db_session, part_name, query):
    service = PartService(db_session)
    service.create(name=part_name)
    service.create(name="Filter 100X")
    results = service.search(query)
    assert len(results) == 1
    assert results[0].name == part_name


def test_restore_archived_part_resets_quantity_and_preserves_history(db_session):
    from app.repositories.inventory_repository import InventoryRepository
    from app.services.inventory_service import InventoryService

    service = PartService(db_session)
    part = service.create(name="Brake Disc", article_number="BD-RESTORE")
    InventoryService(db_session).receive(part.id, 12, "Initial stock")
    original_history = InventoryService(db_session).get_history(part.id)
    assert len(original_history) == 1

    service.deactivate(part.id)
    restored = service.restore(part.id)

    assert restored.is_active is True
    inventory = InventoryRepository(db_session).get_by_part_id(part.id)
    assert inventory.quantity == 0
    assert len(InventoryService(db_session).get_history(part.id)) == 1


def test_create_with_archived_article_requires_restore(db_session):
    from app.services.part_service import InactivePartExists

    service = PartService(db_session)
    part = service.create(name="Old Part", article_number="OLD-001")
    service.deactivate(part.id)

    with pytest.raises(InactivePartExists) as error:
        service.create(name="New Part", article_number="old-001")

    assert error.value.part_id == part.id
    assert service.restore(error.value.part_id).is_active is True


def test_create_rejects_duplicate_active_article_case_insensitively(db_session):
    service = PartService(db_session)
    service.create(name="Part A", article_number="DUP-001")
    with pytest.raises(ValueError, match="уже существует"):
        service.create(name="Part B", article_number="dup-001")


def test_permanently_delete_archived_part_removes_inventory_and_history(db_session):
    from sqlalchemy import func, select
    from app.models import Inventory, Part, StockMovement
    from app.models.stock_movement import MovementType

    service = PartService(db_session)
    part = service.create("Тестовая запчасть", "TEST-DELETE")
    inventory = db_session.scalar(select(Inventory).where(Inventory.part_id == part.id))
    inventory.quantity = 7
    db_session.add(StockMovement(
        inventory_id=inventory.id, movement_type=MovementType.RECEIPT,
        quantity=7, quantity_after=7, comment="Тест",
    ))
    db_session.commit()
    service.deactivate(part.id)

    service.permanently_delete(part.id)

    assert db_session.get(Part, part.id) is None
    assert db_session.scalar(select(func.count()).select_from(Inventory)) == 0
    assert db_session.scalar(select(func.count()).select_from(StockMovement)) == 0


def test_clear_archive_preserves_active_parts_and_deletes_only_archived(db_session):
    from sqlalchemy import select
    from app.models import Inventory, Part, StockMovement

    service = PartService(db_session)
    active = service.create("Активная", "ACTIVE-1")
    archived = service.create("Архивная", "ARCHIVE-1")
    service.deactivate(archived.id)

    deleted_count = service.permanently_delete_all_archived()

    assert deleted_count == 1
    assert db_session.get(Part, active.id) is not None
    assert db_session.get(Part, archived.id) is None
    assert db_session.scalar(select(Inventory.part_id).where(Inventory.part_id == active.id)) == active.id
    assert db_session.scalar(select(Inventory.part_id).where(Inventory.part_id == archived.id)) is None
