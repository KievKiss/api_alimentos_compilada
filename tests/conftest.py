from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

from backend.app.db.session import SessionLocal
from backend.app.main import app
from backend.app.repositories.auth_repository import AuthRepository
from backend.app.services.auth_service import AuthService

TABLES_TO_TRUNCATE = [
    'food_sources',
    'food_aliases',
    'food_barcodes',
    'foods',
    'categories',
    'brands',
    'import_jobs',
    'admin_users',
]


@pytest.fixture(autouse=True)
def reset_database() -> Generator[None, None, None]:
    db = SessionLocal()
    try:
        db.execute(text(f"TRUNCATE TABLE {', '.join(TABLES_TO_TRUNCATE)} RESTART IDENTITY CASCADE"))
        db.commit()
        yield
    finally:
        db.close()


@pytest.fixture()
def client() -> Generator[TestClient, None, None]:
    db = SessionLocal()
    try:
        AuthService(AuthRepository(db)).bootstrap_admin()
    finally:
        db.close()
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture()
def admin_token(client: TestClient) -> str:
    response = client.post('/auth/login', json={'username': 'admin', 'password': 'admin123'})
    payload = response.json()
    return payload['data']['access_token']
