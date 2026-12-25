import os
from contextlib import asynccontextmanager

import httpx
from fastapi import FastAPI, HTTPException, Request
from pydantic import BaseModel, Field, ValidationError


@asynccontextmanager
async def lifespan(app: FastAPI):
    async with httpx.AsyncClient(
        base_url=os.getenv("MENU_URL", "http://127.0.0.1:8001"),
        timeout=httpx.Timeout(2.0, connect=1.0),
        trust_env=False,
    ) as client:
        app.state.menu = client
        yield


app = FastAPI(title="Заказы", lifespan=lifespan)


class OrderInput(BaseModel):
    pizza_id: int = Field(gt=0)
    quantity: int = Field(ge=1, le=20)


class Pizza(BaseModel):
    id: int = Field(gt=0, strict=True)
    price: int = Field(ge=0, strict=True)


@app.get("/health")
async def health():
    return {"status": "ok"}


@app.post("/preview")
async def preview(data: OrderInput, request: Request):
    menu = request.app.state.menu
    try:
        response = await menu.get(f"/pizzas/{data.pizza_id}")
    except httpx.TimeoutException as exc:
        raise HTTPException(504, "Не дождались ответа меню") from exc
    except httpx.RequestError as exc:
        raise HTTPException(503, "Меню недоступно") from exc

    if response.status_code == 404:
        raise HTTPException(404, "Пицца не найдена")
    if response.status_code != 200:
        raise HTTPException(502, "Неожиданный статус от меню")

    try:
        pizza = Pizza.model_validate_json(response.content)
    except ValidationError as exc:
        raise HTTPException(502, "Неверный формат ответа меню") from exc
    if pizza.id != data.pizza_id:
        raise HTTPException(502, "Меню вернуло другую пиццу")

    return {
        "pizza_id": pizza.id,
        "quantity": data.quantity,
        "total": pizza.price * data.quantity,
    }
