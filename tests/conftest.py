import os
import sys
import pytest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

os.environ.setdefault("SECRET_KEY", "test-secret-key")
os.environ.setdefault("INTERNAL_API_SECRET", "test-internal-secret")


@pytest.fixture(scope="session", autouse=True)
def _seed_catalog():
    import database
    database.seed_database()