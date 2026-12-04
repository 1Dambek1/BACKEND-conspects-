import pytest
from fastapi.testclient import TestClient

from app.main import app, get_menu


@pytest.fixture
def menu():
    return {1: {"id": 1, "name": "Тестовая пицца", "price": 30000}}


@pytest.fixture
def test_app(menu):
    previous = app.dependency_overrides.copy()
    app.dependency_overrides[get_menu] = lambda: menu
    try:
        yield app
    finally:
        app.dependency_overrides.clear()
        app.dependency_overrides.update(previous)


@pytest.fixture
def client(test_app):
    with TestClient(test_app) as client:
        yield client


@pytest.fixture
def anyio_backend():
    return "asyncio"
