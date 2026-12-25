from locust import HttpUser, between, task


def check_response(response, expected):
    if response.status_code == 0:
        # Locust сам запишет причину сетевой ошибки.
        return
    if response.status_code != 200:
        response.failure(f"Ожидали HTTP 200, получили {response.status_code}")
        return
    try:
        data = response.json()
    except ValueError:
        response.failure("В ответе нет корректного JSON")
        return
    if data != expected:
        response.failure("Данные в ответе отличаются от ожидаемых")


class PizzaUser(HttpUser):
    host = "http://127.0.0.1:8000"
    wait_time = between(0.5, 1.5)

    @task(3)
    def view_pizza(self):
        with self.client.get(
            "/pizzas/1", catch_response=True, timeout=3, allow_redirects=False
        ) as response:
            check_response(response, {"id": 1, "name": "Маргарита", "price": 50000})

    @task(1)
    def preview_order(self):
        with self.client.post(
            "/orders/preview",
            json={"pizza_id": 1, "quantity": 2},
            catch_response=True,
            timeout=3,
            allow_redirects=False,
        ) as response:
            check_response(response, {"pizza_id": 1, "quantity": 2, "total": 100000})
