import pytest

from app.pricing import total_price


def test_two_pizzas():
    price = 30000
    quantity = 2

    result = total_price(price, quantity)

    assert result == 60000


@pytest.mark.parametrize(
    "price, quantity, expected",
    [(30000, 1, 30000), (30000, 3, 90000), (0, 2, 0), (19999, 2, 39998)],
)
def test_total_price(price, quantity, expected):
    assert total_price(price, quantity) == expected


@pytest.mark.parametrize("quantity", [0, -1])
def test_invalid_quantity(quantity):
    with pytest.raises(ValueError, match="quantity must be positive"):
        total_price(30000, quantity)


def test_negative_price():
    with pytest.raises(ValueError, match="price must be non-negative"):
        total_price(-1, 1)
