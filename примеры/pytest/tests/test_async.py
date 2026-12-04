import pytest
from httpx import ASGITransport, AsyncClient


@pytest.mark.anyio
@pytest.mark.api
async def test_get_pizza_async(test_app):
    transport = ASGITransport(app=test_app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/pizzas/1")
    assert response.status_code == 200
    assert response.json()["name"] == "Тестовая пицца"
