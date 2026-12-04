import pytest

pytestmark = pytest.mark.api


def test_health(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_get_pizza(client):
    response = client.get("/pizzas/1")
    assert response.status_code == 200
    assert response.json() == {"id": 1, "name": "Тестовая пицца", "price": 30000}


def test_missing_pizza(client):
    response = client.get("/pizzas/999")
    assert response.status_code == 404
    assert response.json()["detail"] == "Пицца не найдена"


def test_order_total(client):
    response = client.post("/orders/preview", json={"pizza_id": 1, "quantity": 2})
    assert response.status_code == 200
    assert response.json() == {"pizza_id": 1, "quantity": 2, "total": 60000}


def test_order_for_missing_pizza(client):
    response = client.post("/orders/preview", json={"pizza_id": 999, "quantity": 1})
    assert response.status_code == 404


@pytest.mark.parametrize("quantity", [0, -1, 21, "много"])
def test_invalid_order_quantity(client, quantity):
    response = client.post(
        "/orders/preview", json={"pizza_id": 1, "quantity": quantity}
    )
    assert response.status_code == 422
    assert any(error["loc"][-1] == "quantity" for error in response.json()["detail"])


def test_changed_menu(client, menu):
    menu[1]["price"] = 45000
    response = client.post("/orders/preview", json={"pizza_id": 1, "quantity": 2})
    assert response.status_code == 200
    assert response.json()["total"] == 90000
