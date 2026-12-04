# Пример: pytest и FastAPI

Небольшое меню пицц и предпросмотр суммы заказа. Данные находятся в памяти: PostgreSQL и Redis для этого примера не нужны.

Из этой папки в PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pytest -q
```

В Linux после создания окружения используй `.venv/bin/python` вместо `.\.venv\Scripts\python.exe`.

Для отчёта покрытия:

```powershell
.\.venv\Scripts\python.exe -m pytest --cov=app --cov-branch --cov-report=term-missing
```

Цены — целые копейки. Тесты проверяют расчёт, ошибки, HTTP-ответы, изоляцию данных и асинхронный клиент. `test_tools.py` отдельно показывает встроенные фикстуры pytest.

- [Подробный конспект pytest](<../../Pytest — тестирование Python и FastAPI.md>).
- [Конспект CI/CD](<../../CI CD — проверки и выкладка backend.md>).
- [Шаблон CI](ci.yml.example) — подготовлен для `.github/workflows/tests.yml` в корне репозитория конспектов. Из этой папки он автоматически не запускается. Если выносишь пример в отдельный репозиторий, поправь пути по конспекту.

Для обычного запуска API:

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
```

Swagger откроется по адресу `http://127.0.0.1:8000/docs`.

В [Dockerfile](Dockerfile) описана сборка того же API. В [compose.prod.yaml](compose.prod.yaml) — запуск готового образа с проверкой `/health`; имя образа берётся из `APP_IMAGE`. Примеры сборки, публикации и обновления есть в конспекте CI/CD. PostgreSQL, миграции и Celery этот учебный API не использует.
