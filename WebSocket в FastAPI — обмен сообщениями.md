# WebSocket в FastAPI — обмен сообщениями

Сделаем небольшое приложение: браузер подключается, получает приветствие и отправляет текст. Сервер проверяет сообщение и возвращает его отправителю. Это **эхо-сервер** — с него удобно начать перед чатом или уведомлениями.

Теория: [WebSocket — основы](<WebSocket — основы.md>). Пример рассчитан на локальное обучение и работает без входа в аккаунт.

## Установка и полный код

```bash
python -m pip install fastapi "uvicorn[standard]"
```

Набор `uvicorn[standard]` включает поддержку WebSocket. Создай `main.py`:

```python
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from pydantic import BaseModel, ConfigDict, Field, ValidationError

app = FastAPI()


class Message(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    text: str = Field(min_length=1, max_length=500)


@app.get("/")
def home():
    return {"message": "Открой Console в инструментах разработчика браузера"}


@app.websocket("/ws")
async def messages(websocket: WebSocket):
    await websocket.accept()

    try:
        await websocket.send_json({"type": "connected", "message": "Соединение открыто"})

        while True:
            raw = await websocket.receive_text()

            try:
                message = Message.model_validate_json(raw)
            except ValidationError:
                await websocket.send_json({
                    "type": "error",
                    "message": "Нужен JSON с полем text: от 1 до 500 символов",
                })
                continue

            await websocket.send_json({"type": "echo", "text": message.text})

    except WebSocketDisconnect:
        print("Клиент отключился")
```

Запусти сервер из папки с файлом:

```bash
uvicorn main:app --reload
```

## Что делают основные строки

| Строка | Значение |
| --- | --- |
| `@app.websocket("/ws")` | Путь для WebSocket-подключения |
| `await websocket.accept()` | Принять подключение |
| `await websocket.receive_text()` | Подождать следующее текстовое сообщение |
| `await websocket.send_json(...)` | Отправить JSON этому клиенту |
| `while True` | Продолжать принимать сообщения по тому же соединению |
| `except WebSocketDisconnect` | Закончить обработчик после отключения клиента |

Во время `await receive_text()` обработчик ждёт, и event loop может обслуживать другие подключения. Цикл не крутится впустую. `time.sleep()` или долгие вычисления внутри него будут задерживать другие задачи — это та же [асинхронность](<Асинхронность и многопоточность — основы.md>), которую уже разбирали.

Здесь используются методы WebSocket из Starlette, на котором построен FastAPI. Есть также `send_text()`, `receive_json()` и `close()`. [Методы WebSocket](https://starlette.dev/websockets/).

## Подключаем браузер

Открой [http://127.0.0.1:8000/](http://127.0.0.1:8000/) и вкладку **Console** в инструментах разработчика (`F12`). Выполни:

```javascript
window.ws = new WebSocket("ws://127.0.0.1:8000/ws");

ws.addEventListener("open", () => {
    console.log("Подключились");
    ws.send(JSON.stringify({text: "Привет!"}));
});

ws.addEventListener("message", (event) => {
    console.log("Ответ сервера:", JSON.parse(event.data));
});

ws.addEventListener("close", (event) => {
    console.log("Соединение закрыто, код:", event.code);
});

ws.addEventListener("error", () => {
    console.log("Ошибка соединения");
});
```

Появятся два ответа: `{"type":"connected", ...}` и `{"type":"echo","text":"Привет!"}`. Первый сервер отправил сразу после подключения, второй — после получения текста.

Теперь отправь ещё одно сообщение из Console:

```javascript
if (ws.readyState === WebSocket.OPEN) {
    ws.send(JSON.stringify({text: "Ещё одна пицца"}));
}
```

`JSON.stringify()` превращает объект JavaScript в строку JSON, а `JSON.parse()` разбирает строку ответа. Не отправляй обычный объект через `ws.send({text: "Привет"})`: это не JSON.

WebSocket-маршруты не отображаются как обычные HTTP-операции Swagger. Для этого примера используем браузерную Console, а обмен можно посмотреть в **Network → WS**.

## Ошибка сообщения не обязана закрывать соединение

После подключения попробуй по очереди:

```javascript
ws.send(JSON.stringify({text: "   "}));
ws.send("это не JSON");
ws.send(JSON.stringify({text: "Теперь всё правильно"}));
```

На первые два сообщения сервер ответит `type: "error"`, а на третье — `type: "echo"`. Пробелы убираются настройкой Pydantic, поэтому пустой текст не проходит проверку. Некорректный JSON тоже вызывает `ValidationError` в `model_validate_json()`.

Для WebSocket мы вызываем [Pydantic](<Pydantic — проверка данных.md>) самостоятельно. Возвращаемое сообщение об ошибке — наш формат; автоматического HTTP-ответа `422` здесь нет. Пример принимает текстовые сообщения с JSON, передачу бинарных файлов нужно реализовывать отдельно.

## Отключение и несколько вкладок

Закрыть соединение со стороны браузера:

```javascript
ws.close(1000, "Проверка завершена");
```

`1000` означает обычное завершение. На сервере ожидание следующего сообщения закончится `WebSocketDisconnect`, и обработчик выйдет. После этого для общения нужно создать новый `WebSocket`.

Открой две вкладки и подключись из каждой. У каждой свой вызов `messages()` и свой объект `websocket`. Ответ на сообщение первой вкладки появится только в ней.

Для чата нужна дополнительная логика: зарегистрировать подключение в комнате, разослать сообщение её участникам и убрать отключившегося клиента. Очистку списка делают в `finally`, потому что ошибка возможна и при отправке. Простая рассылка через `for ... await send_json(...)` может задерживаться на медленном клиенте; в большом чате используют отдельные очереди отправки с ограничением размера. Список в памяти работает только в пределах одного процесса.

## Что пригодится при подключении базы

Для нового сообщения открой сессию БД, сохрани данные, сделай `commit()` и закрой сессию. Затем отправляй событие клиентам. Не держи транзакцию открытой всё время, пока человек сидит в чате, и не используй один `AsyncSession` одновременно из разных задач.

Если соединение оборвалось после записи, но до получения ответа, клиент может повторить отправку. Для важных сообщений задают ID и проверяют, не обработано ли оно раньше: сам WebSocket не обеспечивает повторную доставку после переподключения.

## Документация

- [WebSocket в FastAPI](https://fastapi.tiangolo.com/advanced/websockets/)
- [Методы WebSocket в Starlette](https://starlette.dev/websockets/)
- [Пример клиента в браузере](https://developer.mozilla.org/en-US/docs/Web/API/WebSockets_API/Writing_WebSocket_client_applications)
- [Проверка моделей Pydantic](https://docs.pydantic.dev/latest/concepts/models/)
- [AsyncSession и одновременные задачи](https://docs.sqlalchemy.org/en/20/orm/extensions/asyncio.html#using-asyncsession-with-concurrent-tasks)
