import pytest
import database
from app import app


@pytest.fixture
def client(tmp_path, monkeypatch):
    test_db = str(tmp_path / "test_n8.db")
    monkeypatch.setattr(database, "DB_FILE", test_db)

    database.init_db()
    conn = database.get_db_connection()
    conn.executemany("""
        INSERT INTO products (id, name, brand, price, era, taste, tags, story)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, [
        ("p1", "Phantom Cigarettes", "Phantom", 25.0, "90s", "Sweet", '["candy"]', "Classic candy"),
        ("p2", "Swad Drops", "Panjon", 15.0, "90s", "Tangy", '["candy"]', "Tangy drops"),
        ("p3", "Mango Bite", "Parle", 10.0, "90s", "Fruity", '["toffee"]', "Mango toffee"),
        ("p4", "Kismi Bar", "Parle", 12.0, "90s", "Sweet", '["toffee"]', "Cardamom toffee"),
    ])
    database.seed_dark_stores(conn, ["p1", "p2", "p3", "p4"])
    conn.commit()
    conn.close()

    app.config["TESTING"] = True
    with app.test_client() as test_client:
        yield test_client


@pytest.mark.parametrize("invalid_pincode", [
    "12345",
    "4000011",
    "40000a",
    "abcdef",
    "",
    "      ",
    "400 001",
    " 400001",
    "400001 ",
    "' OR '1'='1",
    "400001; DROP TABLE stores;--",
])
def test_invalid_pincodes_rejected_with_400(client, invalid_pincode):
    res = client.get("/api/availability", query_string={"pincode": invalid_pincode})
    assert res.status_code == 400


def test_pincode_with_no_store_returns_not_delivering_message(client):
    res = client.get("/api/availability", query_string={"pincode": "500001"})
    assert res.status_code == 404
    data = res.get_json()
    assert data["deliverable"] is False
    assert data["message"] == "We don't deliver here yet"


def test_city_dark_stores_have_different_stock(client):
    mum = client.get("/api/availability", query_string={"pincode": "400001"}).get_json()
    assert mum["deliverable"] is True
    assert "Mumbai" in mum["store"]["name"]
    assert len(mum["products"]) == 4

    vja = client.get("/api/availability", query_string={"pincode": "520001"}).get_json()
    assert vja["deliverable"] is True
    assert "Vijayawada" in vja["store"]["name"]
    assert len(vja["products"]) == 2


def test_store_with_zero_stock_returns_empty_product_list(client):
    res = client.get("/api/availability", query_string={"pincode": "999999"})
    assert res.status_code == 200
    data = res.get_json()
    assert data["deliverable"] is True
    assert data["products"] == []