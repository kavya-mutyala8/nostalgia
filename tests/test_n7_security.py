import os
import pytest
import database
import app as app_module
from app import app


@pytest.fixture
def client(tmp_path, monkeypatch):
    test_db = str(tmp_path / "test_n7.db")
    monkeypatch.setattr(database, "DB_FILE", test_db)
    app_module.FAILED_LOGINS.clear()

    database.init_db()
    conn = database.get_db_connection()
    conn.execute("""
        INSERT INTO products (id, name, brand, price, era, taste, tags, story)
        VALUES (
            'xss-prod',
            '<b>Phantom</b> <script>alert("xss")</script>',
            'Phantom',
            20.0,
            '90s',
            'Sweet',
            '["candy"]',
            'Story with <b>bold</b> and <script>window.hacked=true</script>'
        )
    """)
    conn.commit()
    conn.close()

    app.config["TESTING"] = True
    with app.test_client() as test_client:
        yield test_client


def test_idor_user_a_cannot_see_user_b_order(client):
    client.post("/api/register", json={"username": "user_a", "password": "password123"})
    client.post("/api/cart", json={"product_id": "xss-prod", "quantity": 1})
    order_id = client.post("/api/orders").get_json()["order_id"]

    client.post("/api/logout")
    client.post("/api/register", json={"username": "user_b", "password": "password123"})

    assert client.get(f"/api/orders/{order_id}").status_code == 404
    assert client.get(f"/orders/{order_id}/track").status_code == 404


def test_sql_injection_across_all_inputs(client):
    sqli_payloads = [
        "' OR '1'='1",
        "'; DROP TABLE users;--",
        "1 UNION SELECT id, username, password_hash, created_at FROM users--",
    ]

    for payload in sqli_payloads:
        assert client.get("/api/products", query_string={"q": payload}).status_code in (200, 400)
        assert client.get("/api/products", query_string={"era": payload}).status_code in (200, 400)
        assert client.get("/api/products", query_string={"taste": payload}).status_code in (200, 400)
        assert client.get(f"/api/products/{payload}").status_code in (400, 404)

        reg = client.post("/api/register", json={"username": payload, "password": "password123"})
        assert reg.status_code in (201, 400, 409)
        login = client.post("/api/login", json={"username": payload, "password": "wrongpassword"})
        assert login.status_code in (400, 401, 429)


def test_xss_escaped_as_plain_text_in_rendered_html(client):
    client.post("/api/register", json={"username": "xss_tester", "password": "password123"})
    client.post("/api/cart", json={"product_id": "xss-prod", "quantity": 1})
    order_id = client.post("/api/orders").get_json()["order_id"]

    page = client.get(f"/orders/{order_id}/track")
    html = page.get_data(as_text=True)

    assert '<script>alert("xss")</script>' not in html
    assert '&lt;script&gt;alert(&#34;xss&#34;)&lt;/script&gt;' in html
    assert '&lt;b&gt;Phantom&lt;/b&gt;' in html


def test_password_is_hashed_and_login_attempts_rate_limited(client):
    raw_pw = "SuperSecretPass99"
    client.post("/api/register", json={"username": "secureuser", "password": raw_pw})

    conn = database.get_db_connection()
    row = conn.execute("SELECT password_hash FROM users WHERE username = 'secureuser'").fetchone()
    conn.close()

    assert row is not None
    assert row["password_hash"] != raw_pw
    assert raw_pw not in row["password_hash"]

    client.post("/api/logout")

    for attempt in range(5):
        res = client.post("/api/login", json={"username": "secureuser", "password": "wrong"})
        if attempt < 4:
            assert res.status_code == 401
        else:
            assert res.status_code == 429

    blocked = client.post("/api/login", json={"username": "secureuser", "password": raw_pw})
    assert blocked.status_code == 429


def test_input_validation_everywhere(client):
    assert client.post("/api/register", data="not-json", content_type="application/json").status_code == 400
    assert client.post("/api/register", json={"username": ["list"], "password": 12345}).status_code == 400

    assert client.post("/api/register", json={"username": "ab", "password": "123"}).status_code == 400

    client.post("/api/register", json={"username": "validator", "password": "password123"})
    assert client.post("/api/cart", json={"product_id": "xss-prod", "quantity": True}).status_code == 400
    assert client.post("/api/cart", json={"product_id": "xss-prod", "quantity": -5}).status_code == 400
    assert client.post("/api/cart", json={"product_id": "xss-prod", "quantity": 500}).status_code == 400
    assert client.get("/api/products", query_string={"q": "x" * 150}).status_code == 400


def test_no_secrets_tracked_in_gitignore():
    assert os.path.exists(".gitignore")
    with open(".gitignore", "r", encoding="utf-8") as f:
        ignore_content = f.read()
    assert ".env" in ignore_content