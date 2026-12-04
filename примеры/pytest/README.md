# Пример: pytest и FastAPI

Небольшое меню пицц и предпросмотр суммы заказа. Данные находятся в памяти: PostgreSQL и Redis для этого примера не нужны.

Из этой папки в PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m ruff check app tests
.\.venv\Scripts\python.exe -m ruff format --check app tests
.\.venv\Scripts\python.exe -m pytest -q
```

В Linux после создания окружения используй `.venv/bin/python` вместо `.\.venv\Scripts\python.exe`.

Для автоисправлений и форматирования локально:

```powershell
.\.venv\Scripts\python.exe -m ruff check --fix app tests
.\.venv\Scripts\python.exe -m ruff format app tests
```

После этого посмотри `git diff` и снова запусти проверки. Настройки Ruff находятся в [pyproject.toml](pyproject.toml), версия закреплена в `requirements-dev.txt`. Шаблон CI проверяет Ruff и форматирование перед запуском pytest.

Для отчёта покрытия:

```powershell
.\.venv\Scripts\python.exe -m pytest --cov=app --cov-branch --cov-report=term-missing
```

Цены — целые копейки. Тесты проверяют расчёт, ошибки, HTTP-ответы, изоляцию данных и асинхронный клиент. `test_tools.py` отдельно показывает встроенные фикстуры pytest.

- [Подробный конспект pytest](<../../Pytest — тестирование Python и FastAPI.md>).
- [Конспект Ruff](<../../Ruff — проверка и форматирование кода.md>).
- [Конспект CI/CD](<../../CI CD — проверки и выкладка backend.md>).
- [Шаблон CI](ci.yml.example) — подготовлен для `.github/workflows/tests.yml` в корне репозитория конспектов. Из этой папки он автоматически не запускается. Если выносишь пример в отдельный репозиторий, поправь пути по конспекту.

Для обычного запуска API:

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
```

Swagger откроется по адресу `http://127.0.0.1:8000/docs`.

В [Dockerfile](Dockerfile) описана сборка того же API. В [compose.prod.yaml](compose.prod.yaml) — запуск готового образа с проверкой `/health`; имя образа берётся из `APP_IMAGE`. Примеры сборки, публикации и обновления есть в конспекте CI/CD. PostgreSQL, миграции и Celery этот учебный API не использует.
