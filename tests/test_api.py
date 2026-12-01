import pytest
from app import app, get_db_connection

@pytest.fixture
def client():
    app.config["TESTING"] = True
    with app.test_client() as client:
        yield client

def test_get_all_products(client):
    response = client.get("/api/products")
    assert response.status_code == 200
    data = response.get_json()
    assert isinstance(data, list)
    assert len(data) == 10

def test_get_single_product_not_found(client):
    response = client.get("/api/products/definitely-not-a-real-id-999")
    assert response.status_code == 404
    data = response.get_json()
    assert "error" in data

def test_search_parameterized_safety(client):
    malicious_query = "' OR 1=1; --"
    response = client.get(f"/api/products?search={malicious_query}")
    assert response.status_code == 200
    data = response.get_json()
    assert isinstance(data, list)

def test_empty_search_parameters(client):
    response = client.get("/api/products?search=&era=&taste=")
    assert response.status_code == 200
    data = response.get_json()
    assert len(data) == 10

def test_get_single_product_valid(client):
    all_products = client.get("/api/products").get_json()
    first_id = all_products[0]["id"]
    
    response = client.get(f"/api/products/{first_id}")
    assert response.status_code == 200
    data = response.get_json()
    assert data["id"] == first_id
    assert "name" in data

def test_filter_by_era_and_taste(client):
    all_products = client.get("/api/products").get_json()
    sample_era = all_products[0]["era"]
    sample_taste = all_products[0]["taste"]

    response = client.get(f"/api/products?era={sample_era}&taste={sample_taste}")
    assert response.status_code == 200
    data = response.get_json()
    assert len(data) >= 1
    for item in data:
        assert item["era"] == sample_era
        assert item["taste"] == sample_taste