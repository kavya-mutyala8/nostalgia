import pytest
import database
from app import app


@pytest.fixture
def client(tmp_path, monkeypatch):
    test_db = str(tmp_path / "test_nostalgia.db")
    monkeypatch.setattr(database, "DB_FILE", test_db)

    database.init_db()
    conn = database.get_db_connection()
    conn.execute("""
        INSERT INTO products (id, name, brand, price, era, taste, tags, story)
        VALUES ('p1', 'Phantom Cigarettes', 'Phantom', 25.0, '90s', 'Sweet', '["candy"]', 'Classic sweet candy')
    """)
    conn.commit()
    conn.close()

    app.config["TESTING"] = True
    with app.test_client() as test_client:
        yield test_client


def test_register_login_and_validation(client):
    res = client.post("/api/register", json={"username": "", "password": ""})
    assert res.status_code == 400

    res = client.post("/api/register", json={"username": "a" * 100, "password": "secret"})
    assert res.status_code == 400

    res = client.post("/api/register", json={"username": "valli", "password": "mypassword123"})
    assert res.status_code == 201

    res = client.post("/api/register", json={"username": "valli", "password": "anotherpassword"})
    assert res.status_code == 409

    client.post("/api/logout")
    res = client.post("/api/login", json={"username": "valli", "password": "wrongpassword"})
    assert res.status_code == 401

    res = client.post("/api/login", json={"username": "valli", "password": "mypassword123"})
    assert res.status_code == 200


def test_logged_out_user_cannot_order(client):
    res = client.post("/api/orders")
    assert res.status_code == 401


def test_cart_order_and_price_manipulation_protection(client):
    client.post("/api/register", json={"username": "buyer1", "password": "password123"})

    res = client.post("/api/cart", json={"product_id": "p1", "quantity": 2, "price": 0.01})
    assert res.status_code == 200

    order_res = client.post("/api/orders", json={"total_amount": 0.01, "price": 0.01})
    assert order_res.status_code == 201
    data = order_res.get_json()
    assert data["status"] == "placed"
    assert data["total_amount"] == 50.0  

    hist = client.get("/api/orders").get_json()["orders"]
    assert len(hist) == 1
    assert hist[0]["total_amount"] == 50.0

    client.post("/api/logout")
    client.post("/api/register", json={"username": "buyer2", "password": "password123"})
    hist2 = client.get("/api/orders").get_json()["orders"]
    assert len(hist2) == 0