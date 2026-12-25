# Пиццерия на FastAPI и Nginx

[Меню](menu/main.py) хранит цены в копейках. [Заказы](orders/main.py) запрашивают цену у меню и считают сумму. [Nginx](default.conf) принимает запросы на одном порту и выбирает сервис по началу пути.

Конспекты к примеру — [микросервисы](<../../Микросервисы — как сервисы общаются между собой.md>) и [Nginx](<../../Nginx — как направлять запросы в FastAPI.md>).

## Запуск через Docker Compose

Открой терминал в этой папке. Для запуска нужны Docker с Linux-контейнерами и Compose.

```bash
docker compose config --quiet
docker compose up -d --build --wait
docker compose ps
docker compose exec nginx nginx -t
```

Файл [compose.yaml](compose.yaml) собирает два образа по одному [Dockerfile](Dockerfile). Аргумент `SERVICE` выбирает код и зависимости для каждого образа. Наружу открыт только порт Nginx на `127.0.0.1:8080`.

1. Открой [первую пиццу](http://127.0.0.1:8080/menu/pizzas/1). У «Маргариты» цена `50000`.
2. Открой [Swagger заказов](http://127.0.0.1:8080/orders/docs), выбери `POST /preview` и нажми **Try it out**.
3. Вставь JSON ниже и нажми **Execute**. Ожидается `200` и поле `total` со значением `100000`, то есть 1 000 ₽.

```json
{"pizza_id": 1, "quantity": 2}
```

Это же можно проверить в PowerShell.

```powershell
Invoke-RestMethod -Uri 'http://127.0.0.1:8080/menu/pizzas/1'
Invoke-RestMethod -Method Post -Uri 'http://127.0.0.1:8080/orders/preview' -ContentType 'application/json' -Body '{"pizza_id":1,"quantity":2}'
```

У меню есть [свой Swagger](http://127.0.0.1:8080/menu/docs). По адресу `/` Nginx специально возвращает `404`.

## Как увидеть сбой

Замени `pizza_id` на `999` и проверь ответ `404`. Верни `pizza_id: 1` и поставь `quantity: 0` для проверки `422`.

Теперь останови только меню.

```bash
docker compose stop menu
```

Проверь [состояние заказов](http://127.0.0.1:8080/orders/health) и повтори корректный POST. Процесс заказов отвечает, но посчитать сумму без цены не может. При ошибке соединения ожидается `503`, при тайм-ауте — `504`.

Посмотри последние запросы, верни меню и повтори расчёт после запуска.

```bash
docker compose logs --tail 20 nginx orders menu
docker compose start menu
docker compose ps
```

Если контейнер меню пересоздали и его IP изменился, перезагрузи конфигурацию Nginx после проверки через `nginx -t`.

```bash
docker compose exec nginx nginx -t
docker compose exec nginx nginx -s reload
```

Чтобы остановить пример и удалить его контейнеры, выполни `docker compose down`.

## Как проверить два сервиса без Docker

Для практики с HTTP можно запустить приложения напрямую с Python 3.13 в двух терминалах PowerShell. В первом создай окружение и запусти меню.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r menu/requirements.txt -r orders/requirements.txt
.\.venv\Scripts\python.exe -m uvicorn main:app --app-dir menu --host 127.0.0.1 --port 8001
```

Во втором терминале из этой же папки запусти заказы.

```powershell
.\.venv\Scripts\python.exe -m uvicorn main:app --app-dir orders --host 127.0.0.1 --port 8002
```

Открой [меню на порту 8001](http://127.0.0.1:8001/pizzas/1) и [Swagger заказов на порту 8002](http://127.0.0.1:8002/docs). В этом варианте Nginx не участвует. Путь для расчёта — `POST http://127.0.0.1:8002/preview`. Останови оба процесса через `Ctrl+C`.
