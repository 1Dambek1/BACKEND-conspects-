from fastapi import Depends, FastAPI, HTTPException
from pydantic import BaseModel, Field

from .pricing import total_price

app = FastAPI(title="Пиццы: пример для pytest")


def get_menu() -> dict:
    return {1: {"id": 1, "name": "Маргарита", "price": 50000}}


class OrderInput(BaseModel):
    pizza_id: int = Field(gt=0)
    quantity: int = Field(ge=1, le=20)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/pizzas/{pizza_id}")
async def get_pizza(pizza_id: int, menu: dict = Depends(get_menu)):
    if pizza_id not in menu:
        raise HTTPException(404, "Пицца не найдена")
    return menu[pizza_id]


@app.post("/orders/preview")
def preview_order(data: OrderInput, menu: dict = Depends(get_menu)):
    if data.pizza_id not in menu:
        raise HTTPException(404, "Пицца не найдена")
    total = total_price(menu[data.pizza_id]["price"], data.quantity)
    return {"pizza_id": data.pizza_id, "quantity": data.quantity, "total": total}
