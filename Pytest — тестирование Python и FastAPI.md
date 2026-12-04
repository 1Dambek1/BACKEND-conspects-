# Pytest — тестирование Python и FastAPI

Поменял расчёт цены — как понять, что заказ из двух пицц всё ещё считается правильно? Можно каждый раз открывать Swagger и вводить числа. А можно один раз написать проверку и запускать её после изменений.

**pytest** находит тесты, выполняет их и показывает, где результат отличается от ожидаемого. Тест — обычная Python-функция: подготовили данные, вызвали код, проверили результат.

Все основные примеры уже собраны в [папке с учебным API](<примеры/pytest/>). Цены там указаны в копейках: `30000` — это 300 рублей. База и Redis для первого запуска не нужны.

## 1. Как запустить готовый пример

Открой терминал в `примеры/pytest`. Для PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pytest -q
```

В Linux после `python -m venv .venv` путь к Python будет `.venv/bin/python`.

Ниже команды записаны как `python -m pytest`: используй Python своего окружения. `python -m` помогает запустить pytest тем же интерпретатором, куда установлены зависимости.

В проекте:

```text
app/
├── __init__.py
├── main.py           # HTTP-обработчики
└── pricing.py        # расчёт суммы
tests/
├── conftest.py       # общие фикстуры
├── test_pricing.py   # функции расчёта
├── test_api.py       # запросы к API
├── test_async.py     # асинхронный клиент
└── test_tools.py     # временный файл и окружение
pytest.ini
requirements.txt
requirements-dev.txt
ci.yml.example
```

pytest обычно ищет файлы `test_*.py` или `*_test.py` и функции, начинающиеся с `test_`. В нашем `pytest.ini` поиск ограничен папкой `tests`. Запускать Uvicorn для этих проверок не нужно. [Первый запуск pytest](https://docs.pytest.org/en/stable/getting-started.html).

## 2. Первый тест и `assert`

Функция из `app/pricing.py`:

```python
def total_price(price: int, quantity: int) -> int:
    if price < 0:
        raise ValueError("price must be non-negative")
    if quantity < 1:
        raise ValueError("quantity must be positive")
    return price * quantity
```

Тест из `tests/test_pricing.py`:

```python
from app.pricing import total_price


def test_two_pizzas():
    price = 30000
    quantity = 2

    result = total_price(price, quantity)

    assert result == 60000
```

Три части теста часто называют **Arrange → Act → Assert**: подготовить → выполнить → проверить. `assert` означает «ожидаю, что условие истинно». Если вернётся `60002`, pytest покажет сравнение `60002 == 60000` и строку ошибки.

Ожидаемое значение здесь написано явно. Не вычисляй его копией проверяемого алгоритма: одинаковая ошибка в двух местах может дать зелёный тест.

## 3. Проверяем несколько случаев через `parametrize`

Вместо четырёх почти одинаковых функций:

```python
import pytest
from app.pricing import total_price


@pytest.mark.parametrize(
    "price, quantity, expected",
    [(30000, 1, 30000), (30000, 3, 90000), (0, 2, 0), (19999, 2, 39998)],
)
def test_total_price(price, quantity, expected):
    assert total_price(price, quantity) == expected
```

pytest запускает тест отдельно для каждой строки данных. Если одна проверка упала, видно, с какими аргументами. Добавляй обычные случаи и границы: одну пиццу, несколько, нулевую цену, максимально разрешённое количество. [Параметризация](https://docs.pytest.org/en/stable/how-to/parametrize.html).

## 4. Ожидаемые ошибки — тоже результат

Для нулевого количества мы ждём `ValueError`:

```python
def test_zero_quantity():
    with pytest.raises(ValueError, match="quantity must be positive"):
        total_price(30000, 0)
```

Тест пройдёт, если внутри блока возникнет нужная ошибка. Если ошибки не будет или возникнет другой тип, тест упадёт. `match` проверяет текст регулярным выражением. Не используй `raises(Exception)` для всего подряд: такой тест может принять случайный сбой за правильное поведение.

## 5. Фикстуры: данные и подготовка перед тестом

**Фикстура** — функция подготовки ресурса. Например, тестового меню, клиента API или сессии базы. pytest передаёт её результат в тест по имени аргумента.

```python
@pytest.fixture
def menu():
    return {1: {"id": 1, "name": "Тестовая пицца", "price": 30000}}


def test_menu_price(menu):
    assert menu[1]["price"] == 30000
```

Вызывать `menu()` внутри теста не требуется. По умолчанию фикстура создаётся заново для каждого теста: изменение цены в одной проверке не должно испортить следующую.

Общие фикстуры лежат в `conftest.py`. Тесты из этой папки и вложенных папок видят их без ручного импорта.

| Scope фикстуры | Как часто создаётся | Когда удобно |
| --- | --- | --- |
| `function` | На каждый тест, по умолчанию | Изменяемые данные, транзакция |
| `module` | На тестовый файл | Дорогая подготовка, общая для файла |
| `session` | На запуск pytest | Например, запуск отдельного тестового сервера |

Общая фикстура может ускорить тесты, но её изменяемое состояние нужно очищать. Здесь `session` — запуск pytest, это не сессия SQLAlchemy. [Фикстуры и их время жизни](https://docs.pytest.org/en/stable/how-to/fixtures.html).

## 6. FastAPI: подменяем источник меню

В нашем API `get_menu()` возвращает обычное меню, а обработчик получает его через `Depends(get_menu)`. В тестах хотим контролировать цену и набор пицц.

Из `tests/conftest.py`:

```python
import pytest
from fastapi.testclient import TestClient
from app.main import app, get_menu


@pytest.fixture
def test_app(menu):
    previous = app.dependency_overrides.copy()
    app.dependency_overrides[get_menu] = lambda: menu
    try:
        yield app
    finally:
        app.dependency_overrides.clear()
        app.dependency_overrides.update(previous)


@pytest.fixture
def client(test_app):
    with TestClient(test_app) as client:
        yield client
```

До `yield` идёт подготовка, тест получает объект, после теста выполняется очистка. `finally` восстанавливает зависимости, даже если проверка упала. Вход в `with TestClient(...)` также запускает lifespan приложения, если он задан.

`dependency_overrides` подменяет конкретную функцию зависимости. Для базы похожим образом подменяют `get_session`, чтобы тесты использовали свою БД. [Подмена зависимостей FastAPI](https://fastapi.tiangolo.com/advanced/testing-dependencies/).

## 7. Проверяем статус и содержимое ответа

```python
def test_order_total(client):
    response = client.post("/orders/preview", json={"pizza_id": 1, "quantity": 2})

    assert response.status_code == 200
    assert response.json() == {"pizza_id": 1, "quantity": 2, "total": 60000}
```

`TestClient` вызывает приложение внутри тестового процесса. Ему не нужен настоящий адрес сервера и открытый порт. Даже `async def`-обработчик можно проверить обычным синхронным тестом через этот клиент.

Для заказа нужны и отрицательные сценарии:

| Запрос | Что проверяем |
| --- | --- |
| Существующая пицца, количество 2 | `200` и правильную сумму |
| Пицца с ID 999 | `404`, потому что такой записи нет |
| Количество 0 или 21 | `422`, ограничения входных данных |
| Количество `"много"` | `422`, неверный тип |

В тестах проверяем важные поля ошибок, а не весь длинный текст библиотеки. Например, что ошибка относится к `quantity`. Текст сообщения Pydantic может поменяться между версиями без изменения нужного поведения API.

Для API с авторизацией добавь отдельные проверки: нет входа → `401`; вошёл, но запрашиваешь чужую запись → `403` или выбранный в проекте `404`; своя запись → `200`.

## 8. Когда тесту самому нужен `await`

Если внутри проверки нужен асинхронный запрос или обращение к `AsyncSession`, используй асинхронный клиент:

```python
import pytest
from httpx import ASGITransport, AsyncClient


@pytest.mark.anyio
async def test_get_pizza_async(test_app):
    transport = ASGITransport(app=test_app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/pizzas/1")
    assert response.status_code == 200
    assert response.json()["name"] == "Тестовая пицца"
```

В примере используется плагин AnyIO и фикстура `anyio_backend`, возвращающая `"asyncio"`. Это выбирает один backend для теста. Альтернативный вариант — `pytest-asyncio` с `@pytest.mark.asyncio`; выбирай одну понятную схему для проекта.

`ASGITransport` сам не запускает lifespan. В нашем приложении нет startup-ресурсов. Если они появятся, для такого теста понадобится управление lifespan, например `LifespanManager` из `asgi-lifespan`. [Асинхронные тесты FastAPI](https://fastapi.tiangolo.com/advanced/async-tests/).

## 9. `monkeypatch`, заглушки и временные файлы

Настройки удобно менять только на время теста:

```python
import os


def test_environment(monkeypatch):
    monkeypatch.setenv("DELIVERY_CITY", "Irkutsk")
    assert os.getenv("DELIVERY_CITY") == "Irkutsk"
```

После теста pytest восстановит окружение. Если настройки читаются один раз и кешируются через `lru_cache`, подставь окружение до первого чтения или сбрось кеш; иначе тест увидит старый объект.

`monkeypatch.setattr()` может временно заменить функцию обращения к платёжному сервису заглушкой. Подменять нужно имя **там, где проверяемый код его использует**: если `app.orders` импортировал `charge`, меняй `app.orders.charge`. Тест с заглушкой проверяет логику приложения, но не доказывает, что настоящий платёжный сервис принимает запрос.

Для файлов есть `tmp_path`: pytest выдаёт отдельную временную папку. Не записывай тестовый заказ в обычный файл с реальными данными. Пример использования есть в [test_tools.py](<примеры/pytest/tests/test_tools.py>). [Подмены](https://docs.pytest.org/en/stable/how-to/monkeypatch.html) и [временные папки](https://docs.pytest.org/en/stable/how-to/tmp_path.html).

## 10. Что именно проверяют разные тесты

| Вид | Пример | Что может остаться непроверенным |
| --- | --- | --- |
| Unit | Расчёт `total_price` | HTTP, база и сеть |
| API-тест в процессе | Pydantic + обработчик + ответ через TestClient | Запуск Uvicorn, прокси и настоящая сеть |
| Интеграционный | Запись заказа и чтение из тестового PostgreSQL | Полный путь через браузер |
| End-to-end | Браузер создаёт заказ в запущенном приложении | Другие сценарии, которые тест не прошёл |

У базы должны быть отдельный тестовый адрес и воспроизводимые данные. Перед тестами применяют миграции, после каждого теста чистят данные или откатывают тестовую транзакцию. Если код сам делает `commit()`, одного внешнего `rollback()` может быть недостаточно: настрой привязку сессии к тестовой транзакции или используй явную очистку.

SQLite полезен для части быстрых проверок, но не заменяет тест на PostgreSQL: типы, ограничения и SQL отличаются. Для Redis проверяй попадание в кэш, промах, TTL и удаление после записи. Это отдельные проверки поверх обычного API-теста.

## 11. Команды на каждый день

Из папки примера:

```bash
python -m pytest
python -m pytest -q
python -m pytest -vv
python -m pytest tests/test_pricing.py
python -m pytest tests/test_api.py::test_order_total
python -m pytest -k "missing or invalid"
python -m pytest -x
python -m pytest --lf
python -m pytest -s
python -m pytest --collect-only -q
python -m pytest -m api
```

`-q` уменьшает вывод, `-vv` показывает детали, `-k` выбирает имена, `-x` останавливает запуск на первом падении, `--lf` повторяет прошлые упавшие проверки, `-s` показывает `print`. `--collect-only` только собирает список тестов.

`-m api` выбирает метку `@pytest.mark.api`. Метка зарегистрирована в `pytest.ini`; `--strict-markers` помогает заметить опечатку в её имени.

## 12. Как читать результат

- `PASSED` — ожидаемое поведение подтвердилось.
- `FAILED` — утверждение не выполнилось или тест столкнулся с неожиданной ошибкой.
- `ERROR` — например, не удалось подготовить фикстуру или импортировать файл.
- `SKIPPED` — тест явно пропущен.
- `XFAIL` — известное ожидаемое падение; `XPASS` — неожиданное прохождение такого теста.

`skip` подходит, когда проверка неприменима в этом окружении. Для известной ошибки можно указать `@pytest.mark.xfail(reason="ссылка на ошибку", strict=True)`: неожиданное прохождение заставит пересмотреть отметку. Не скрывай обычные падения отметкой `skip` ради зелёного CI. [Skip и xfail](https://docs.pytest.org/en/stable/how-to/skipping.html).

Частые причины проблем: запуск не из папки проекта, зависимость не установлена в выбранный Python, данные остались от предыдущего теста, настройка прочиталась до подмены. Тест, который то проходит, то падает без изменения кода, называют **flaky**. Проверяй время, случайность, порядок выполнения и обращения к реальной сети.

## 13. Покрытие — какие участки выполнялись

Плагин `pytest-cov` уже указан в зависимостях примера:

```bash
python -m pytest --cov=app --cov-branch --cov-report=term-missing
python -m pytest --cov=app --cov-branch --cov-report=html
```

Первая команда покажет пропущенные строки в терминале, вторая создаст `htmlcov/index.html`. `--cov-branch` учитывает ветвления. Для CI можно поставить порог, например `--cov-fail-under=90`: ниже него команда завершается ошибкой. [Настройка pytest-cov](https://pytest-cov.readthedocs.io/en/latest/config.html).

100% не означает отсутствие багов: код мог выполниться, а правильность результата никто не проверил. Важнее сценарии: верная сумма, отказ на неверное количество, отсутствие доступа к чужому заказу. Следующий шаг — запуск этих проверок на GitHub: [CI/CD](<CI CD — проверки и выкладка backend.md>).
