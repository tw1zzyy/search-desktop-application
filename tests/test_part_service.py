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
