def total_price(price: int, quantity: int) -> int:
    """Цена в целых копейках, количество — целое число."""
    if price < 0:
        raise ValueError("price must be non-negative")
    if quantity < 1:
        raise ValueError("quantity must be positive")
    return price * quantity
