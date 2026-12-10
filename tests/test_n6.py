import pytest
import database
from app import app


@pytest.fixture
def client(tmp_path, monkeypatch):
    test_db = str(tmp_path / "test_n6.db")
    monkeypatch.setattr(database, "DB_FILE", test_db)

    database.init_db()
    conn = database.get_db_connection()
    conn.execute("""
        INSERT INTO products (id, name, brand, price, era, taste, tags, story)
        VALUES ('p1', 'Swad Digestive Drops', 'Panjon', 15.0, '90s', 'Tangy', '["candy"]', 'Tangy 90s classic')
    """)
    conn.commit()
    conn.close()

    app.config["TESTING"] = True
    with app.test_client() as test_client:
        yield test_client


def _create_user_and_order(client, username):
    client.post("/api/logout")
    client.post("/api/register", json={"username": username, "password": "password123"})
    client.post("/api/cart", json={"product_id": "p1", "quantity": 1})
    order_res = client.post("/api/orders")
    return order_res.get_json()["order_id"]


def test_tracking_reads_database_status_progression(client):
    order_id = _create_user_and_order(client, "alice")

    for status, expected_idx in [
        ("placed", 0),
        ("packed", 1),
        ("out_for_delivery", 2),
        ("delivered", 3),
    ]:
        conn = database.get_db_connection()
        conn.execute("UPDATE orders SET status = ? WHERE id = ?", (status, order_id))
        conn.commit()
        conn.close()

        api_res = client.get(f"/api/orders/{order_id}")
        assert api_res.status_code == 200
        payload = api_res.get_json()
        assert payload["order"]["status"] == status
        assert payload["current_step_index"] == expected_idx

        page_res = client.get(f"/orders/{order_id}/track")
        assert page_res.status_code == 200


def test_unknown_order_returns_404(client):
    client.post("/api/register", json={"username": "alice", "password": "password123"})

    assert client.get("/api/orders/99999").status_code == 404
    assert client.get("/orders/99999/track").status_code == 404


def test_someone_elses_order_is_blocked(client):
    alice_order_id = _create_user_and_order(client, "alice")

    client.post("/api/logout")
    client.post("/api/register", json={"username": "bob", "password": "password123"})

    assert client.get(f"/api/orders/{alice_order_id}").status_code == 404
    assert client.get(f"/orders/{alice_order_id}/track").status_code == 404