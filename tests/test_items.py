import pytest
import database_manager as db
import main


@pytest.fixture
def item_database(tmp_path):
    path = tmp_path / "items.db"
    db.initialise_database(path, seed=True)
    with db.get_connection(path) as connection:
        connection.executescript(
            open(db.ITEM_SEED_PATH, encoding="utf-8").read()
        )
    original = db.DATABASE_PATH
    db.DATABASE_PATH = path
    main.app.config.update(TESTING=True, SECRET_KEY="test-secret")
    yield path
    db.DATABASE_PATH = original


def valid_item(name="Test Item"):
    return (
        1, name, 1, "Rare", "Test description", "Test acquisition",
        2, 5, "/static/images/items/placeholder.svg", 1, "Test notes",
    )


def test_item_migration_preserves_games(item_database):
    assert len(db.list_games(item_database)) == 16
    assert len(db.list_items(item_database)) == 32


def test_item_crud_and_attributes(item_database):
    item_id = db.create_item(valid_item(), [("Durability", "100", "uses")], item_database)
    item, attributes = db.get_item(item_id, item_database)
    assert item["name"] == "Test Item"
    assert attributes[0]["attribute_value"] == "100"

    values = valid_item("Updated Item")
    assert db.update_item(item_id, values, [("Value", "25", "coins")], item_database) == 1
    item, attributes = db.get_item(item_id, item_database)
    assert item["name"] == "Updated Item"
    assert attributes[0]["attribute_name"] == "Value"
    assert db.delete_item(item_id, item_database) == 1


def test_duplicate_item_name(item_database):
    db.create_item(valid_item("Duplicate"), database_path=item_database)
    with pytest.raises(Exception):
        db.create_item(valid_item("duplicate"), database_path=item_database)


def test_invalid_foreign_keys_and_quantities(item_database):
    invalid = (999, "Invalid", 1, "Rare", None, None, 1, 1,
               "/static/images/items/placeholder.svg", 0, None)
    with pytest.raises(Exception):
        db.create_item(invalid, database_path=item_database)

    invalid_quantity = (1, "Negative", 1, "Rare", None, None, -1, 1,
                        "/static/images/items/placeholder.svg", 0, None)
    with pytest.raises(Exception):
        db.create_item(invalid_quantity, database_path=item_database)


def test_filters_sort_and_status(item_database):
    assert db.list_items(item_database, search="Diamond")
    assert db.list_items(item_database, game_id=1)
    assert db.list_items(item_database, category_id=2)
    assert db.list_items(item_database, rarity="Rare")
    assert db.list_items(item_database, status="Missing")
    assert db.list_items(item_database, favourites=True)
    assert len(db.list_items(item_database, sort="rarity")) == 32
    assert len(db.list_items(item_database, sort="status")) == 32


def test_quantity_and_collection_status(item_database):
    item_id = db.create_item(valid_item("Progress"), database_path=item_database)
    assert db.update_item_quantity(item_id, collected=True, database_path=item_database) == 2
    assert db.update_item_quantity(item_id, quantity=5, database_path=item_database) == 5
    item, _ = db.get_item(item_id, item_database)
    assert db.collection_status(item) == "Target reached"


def test_favourite_toggle(item_database):
    item_id = db.create_item(valid_item("Favourite"), database_path=item_database)
    assert db.toggle_item_favourite(item_id, item_database) == 0
    assert db.toggle_item_favourite(item_id, item_database) == 1


def test_game_delete_is_restricted_when_items_exist(item_database):
    db.create_item(valid_item("Protected"), database_path=item_database)
    assert db.delete_game(1, item_database) < 0


@pytest.fixture
def item_client(item_database):
    main.app.config.update(TESTING=True, SECRET_KEY="test-secret")
    with main.app.test_client() as client:
        yield client


def test_item_routes(item_client):
    assert item_client.get("/items").status_code == 200
    assert item_client.get("/items/1").status_code == 200
    assert item_client.get("/items/1/edit").status_code == 200
    assert item_client.get("/items/compare?items=1&items=2").status_code == 200
