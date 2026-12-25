from fastapi import FastAPI, HTTPException

app = FastAPI(title="Меню")

# Цены храним в копейках.
PIZZAS = {
    1: {"id": 1, "name": "Маргарита", "price": 50000},
    2: {"id": 2, "name": "Пепперони", "price": 65000},
}


@app.get("/health")
async def health():
    return {"status": "ok"}


@app.get("/pizzas/{pizza_id}")
async def get_pizza(pizza_id: int):
    if pizza_id not in PIZZAS:
        raise HTTPException(404, "Пицца не найдена")
    return PIZZAS[pizza_id]
